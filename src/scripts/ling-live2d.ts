import { lingPresets, lingActions, lingLimits } from "../data/ling-live2d";
const preferenceKey = "bh3mt:ling-live2d:v1";
const live2dCacheName = "bh3mt-ling-live2d-v24-2";
let corePromise: Promise<void> | undefined;

async function cachedBlobUrl(
  absUrl: string,
  cache: Cache,
  createdUrls: string[],
) {
  let response = await cache.match(absUrl);
  if (!response) {
    const fetched = await fetch(absUrl);
    if (!fetched.ok)
      throw new Error(`Live2D asset ${absUrl} failed (${fetched.status})`);
    try {
      await cache.put(absUrl, fetched.clone());
    } catch {
      /* Storage quota may be restricted; continue with fetched response. */
    }
    response = fetched;
  }
  const blobUrl = URL.createObjectURL(await response.blob());
  createdUrls.push(blobUrl);
  return blobUrl;
}

async function loadCachedModelSource(
  base: string,
  Cubism4ModelSettings: any,
) {
  const modelUrl = `${base}live2d/ling-v24/ling.model3.json?v=v24-2`;
  const createdUrls: string[] = [];
  const revoke = () => {
    while (createdUrls.length) URL.revokeObjectURL(createdUrls.pop()!);
  };
  if (typeof caches === "undefined") return { source: modelUrl, revoke };
  try {
    const cache = await caches.open(live2dCacheName);
    void caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter(
              (key) =>
                key.startsWith("bh3mt-ling-live2d-") &&
                key !== live2dCacheName,
            )
            .map((key) => caches.delete(key)),
        ),
      )
      .catch(() => {});
    const resolvedModelUrl = new URL(modelUrl, location.href).href;
    const configRes = await fetch(resolvedModelUrl);
    if (!configRes.ok) return { source: modelUrl, revoke };
    const config = await configRes.json();
    const refs = config?.FileReferences;
    if (!refs?.Moc || !Array.isArray(refs.Textures))
      return { source: modelUrl, revoke };
    const resolveAsset = (rel: string) => new URL(rel, resolvedModelUrl).href;
    const [mocUrl, ...textureUrls] = await Promise.all([
      cachedBlobUrl(resolveAsset(refs.Moc), cache, createdUrls),
      ...refs.Textures.map((tex: string) =>
        cachedBlobUrl(resolveAsset(tex), cache, createdUrls),
      ),
    ]);
    const settings = new Cubism4ModelSettings({
      ...config,
      url: modelUrl,
      FileReferences: {
        ...refs,
        Moc: mocUrl,
        Textures: textureUrls,
      },
    });
    const origResolve = settings.resolveURL.bind(settings);
    settings.resolveURL = (path: string) =>
      path.startsWith("blob:") ? path : origResolve(path);
    return { source: settings, revoke };
  } catch {
    revoke();
    return { source: modelUrl, revoke: () => {} };
  }
}

function loadCore(base: string) {
  if ((window as any).Live2DCubismCore) return Promise.resolve();
  if (!corePromise)
    corePromise = new Promise<void>((resolve, reject) => {
      const script = document.createElement("script");
      script.src = `${base}vendor/live2d/live2dcubismcore.min.js`;
      script.async = true;
      const timeout = window.setTimeout(
        () => fail(new Error("Cubism Core load timed out")),
        20000,
      );
      const fail = (error: Error) => {
        clearTimeout(timeout);
        script.remove();
        corePromise = undefined;
        reject(error);
      };
      script.onload = () => {
        clearTimeout(timeout);
        if ((window as any).Live2DCubismCore) resolve();
        else fail(new Error("Cubism Core unavailable"));
      };
      script.onerror = () => fail(new Error("Cubism Core failed to load"));
      document.head.append(script);
    });
  return corePromise;
}

export function initLingLive2D() {
  const root = document.querySelector<HTMLElement>(".ling-live2d");
  if (!root || root.dataset.initialized) return;
  root.dataset.initialized = "true";
  const base = root.dataset.base ?? "/";
  const stage = root.querySelector<HTMLElement>(".ling-live2d-stage")!;
  const view = root.querySelector<HTMLElement>(".ling-live2d-view")!;
  const canvas = root.querySelector<HTMLCanvasElement>("canvas")!;
  const poster = root.querySelector<HTMLImageElement>(".ling-live2d-poster")!;
  const notice = root.querySelector<HTMLElement>(".ling-live2d-notice")!;
  const launcher = root.querySelector<HTMLButtonElement>(
    ".ling-live2d-launcher",
  )!;
  const retry = root.querySelector<HTMLButtonElement>(".ling-live2d-retry")!;
  const pause = root.querySelector<HTMLButtonElement>(
    '[data-ling-action="pause"]',
  )!;
  const drag = root.querySelector<HTMLButtonElement>(".ling-live2d-drag")!;
  const dialog = document.querySelector<HTMLDialogElement>("#ling-showcase")!;
  const dialogMount = dialog.querySelector<HTMLElement>(
    ".ling-showcase-mount",
  )!;
  const showcaseButton = root.querySelector<HTMLButtonElement>(
    '[data-ling-action="showcase"]',
  )!;
  const expressionButton = root.querySelector<HTMLButtonElement>(
    '[data-ling-action="expression"]',
  )!;
  const zoomOutput =
    root.querySelector<HTMLOutputElement>(".ling-live2d-zoom")!;
  const settings = root.querySelector<HTMLDetailsElement>(
    ".ling-live2d-settings",
  )!;
  const settingsPanel = settings.querySelector<HTMLElement>(
    ".ling-live2d-settings-panel",
  )!;
  const alignSettings = () => {
    if (!settings.open) return;
    const anchor = settings.getBoundingClientRect();
    const box = view.getBoundingClientRect();
    const width = settingsPanel.getBoundingClientRect().width;
    const left = Math.max(
      10,
      Math.min(
        innerWidth - width - 10,
        anchor.left + anchor.width / 2 - width / 2,
      ),
    );
    settingsPanel.style.left = `${left - anchor.left}px`;
    settingsPanel.style.transform = "none";
    settingsPanel.style.bottom = `${anchor.bottom - box.bottom + 8}px`;
  };
  const presetSelect = root.querySelector<HTMLSelectElement>(
    ".ling-live2d-preset",
  )!;
  const actionSelect = root.querySelector<HTMLSelectElement>(
    ".ling-live2d-action",
  )!;
  const actionStatus = root.querySelector<HTMLOutputElement>(
    ".ling-live2d-action-status",
  )!;
  let preset: (typeof lingPresets)[number] = lingPresets[0];
  let frameDelta = 1 / 30;
  const lastParameters = new Map<string, number>();
  const abort = new AbortController();
  const signal = abort.signal;
  let app: any;
  let model: any;
  let revokeCachedUrls = () => {};
  let pending: Promise<void> | undefined;
  let open = false;
  let paused = false;
  let disposed = false;
  let automaticCanceled = false;
  let zoom = 1;
  let showcaseZoom = 1;
  let showcasing = false;
  let showcaseFace: { x: number; y: number } | undefined;
  let restoreFocus: HTMLElement | null = null;
  let previousOverflow = "";
  let modelPoint: any;
  let interactionIndex = 0;
  let expressionIndex = -1;
  let lastInteraction = -Infinity;
  let idleRemaining = 9 + Math.random() * 7;
  let idlePending = false;
  const lastIdle = new Map<string, number>();
  const nextIdle = (group: string) => {
    const previous = lastIdle.get(group);
    const choices = [0, 1, 2].filter((index) => index !== previous);
    const index = choices[Math.floor(Math.random() * choices.length)];
    lastIdle.set(group, index);
    root.dataset.idleClip = `${group}:${index}`;
    idleRemaining = 9 + Math.random() * 7;
    return index;
  };
  let pointerTarget = { x: 0, y: 0 };
  let position: { x: number; y: number } | undefined;
  let dragging:
    { id: number; x: number; y: number; left: number; top: number } | undefined;
  type DragPart = "earL" | "earR" | "armL" | "armR" | "legL" | "legR" | "head" | "body";
  let partDrag:
    | {
        id: number;
        part: DragPart;
        startX: number;
        startY: number;
        scale: number;
        active: boolean;
      }
    | undefined;
  const dragTargets = new Map<string, number>();
  const dragOffsets = new Map<string, number>();
  const clamp = (value: number, min: number, max: number) =>
    Math.max(min, Math.min(max, value));
  const classifyDrawable = (id: string): DragPart => {
    if (/^ArtMeshEarsL/.test(id)) return "earL";
    if (/^ArtMeshEarsR/.test(id)) return "earR";
    if (
      /^(ArtMeshHandwearL|LingUpperArmFillL|LingWristBridgeL|LingHandBackL|LingPalmL|LingCuffLipL)/.test(
        id,
      )
    )
      return "armL";
    if (
      /^(ArtMeshHandwearR|LingUpperArmFillR|LingWristBridgeR|LingHandBackR|LingPalmR|LingCuffLipR)/.test(
        id,
      )
    )
      return "armR";
    if (/^(ArtMeshLegwearL|ArtMeshFootwearL|ArtMeshBottomwearL)/.test(id))
      return "legL";
    if (
      /^(ArtMeshLegwearR|ArtMeshFootwearR|ArtMeshBottomwearR|ArtMeshTopwearR3)/.test(
        id,
      )
    )
      return "legR";
    if (
      /^(ArtMeshFace|ArtMeshFrontHair|ArtMeshHeadwear|ArtMeshEye|ArtMeshIrides|ArtMeshNose|ArtMeshMouth|LingFringe|LingFaceDepth|LingNoseDepth)/.test(
        id,
      )
    )
      return "head";
    return "body";
  };
  const partLabels: Record<DragPart, string> = {
    earL: "左狐耳",
    earR: "右狐耳",
    armL: "左臂",
    armR: "右臂",
    legL: "左腿",
    legR: "右腿",
    head: "头部",
    body: "身体",
  };
  const setDragTarget = (id: string, value: number) => {
    dragTargets.set(id, value);
    if (!dragOffsets.has(id)) dragOffsets.set(id, 0);
  };
  const updatePartDragTargets = (part: DragPart, nx: number, ny: number) => {
    dragTargets.clear();
    switch (part) {
      case "armL":
        setDragTarget("ParamWristLX", clamp(nx * 0.95, -0.85, 0.85));
        setDragTarget("ParamWristLY", clamp(-ny * 1.0, -0.75, 1.0));
        setDragTarget("ParamWristLZ", clamp(nx * 0.45 - ny * 0.25, -0.8, 0.8));
        setDragTarget("ParamTurnL", clamp(nx * 0.55, -0.85, 0.85));
        setDragTarget("ParamBodyLean", clamp(nx * 0.22, -0.35, 0.35));
        setDragTarget("ParamAngleX", clamp(nx * 4.5, -8, 8));
        break;
      case "armR":
        setDragTarget("ParamWristRX", clamp(-nx * 0.95, -0.85, 0.85));
        setDragTarget("ParamWristRY", clamp(-ny * 1.0, -0.75, 1.0));
        setDragTarget("ParamWristRZ", clamp(-nx * 0.45 + ny * 0.25, -0.8, 0.8));
        setDragTarget("ParamTurnR", clamp(-nx * 0.55, -0.85, 0.85));
        setDragTarget("ParamBodyLean", clamp(nx * 0.22, -0.35, 0.35));
        setDragTarget("ParamAngleX", clamp(nx * 4.5, -8, 8));
        break;
      case "earL":
        setDragTarget("ParamFoxEarPoseL", clamp((nx - ny * 0.65) * 0.75, -0.6, 0.6));
        setDragTarget("ParamFoxEarTipL", clamp((nx - ny * 0.45) * 0.55, -0.45, 0.45));
        setDragTarget("ParamAngleZ", clamp(nx * 6.5, -10, 10));
        setDragTarget("ParamAngleX", clamp(nx * 5.5, -10, 10));
        setDragTarget("ParamBrowLY", clamp(-ny * 0.35, -0.45, 0.45));
        break;
      case "earR":
        setDragTarget("ParamFoxEarPoseR", clamp((-nx - ny * 0.65) * 0.75, -0.6, 0.6));
        setDragTarget("ParamFoxEarTipR", clamp((-nx - ny * 0.45) * 0.55, -0.45, 0.45));
        setDragTarget("ParamAngleZ", clamp(nx * 6.5, -10, 10));
        setDragTarget("ParamAngleX", clamp(nx * 5.5, -10, 10));
        setDragTarget("ParamBrowRY", clamp(-ny * 0.35, -0.45, 0.45));
        break;
      case "head":
        setDragTarget("ParamAngleX", clamp(nx * 18, -20, 20));
        setDragTarget("ParamAngleY", clamp(-ny * 12, -12, 12));
        setDragTarget("ParamAngleZ", clamp(nx * 9.5, -12, 12));
        setDragTarget("ParamEyeBallX", clamp(nx * 0.5, -0.6, 0.6));
        setDragTarget("ParamEyeBallY", clamp(-ny * 0.35, -0.4, 0.4));
        setDragTarget("ParamBodyAngleX", clamp(nx * 4, -6, 6));
        setDragTarget("ParamBodyLean", clamp(nx * 0.25, -0.4, 0.4));
        break;
      case "legL":
        setDragTarget("ParamHipL", clamp(nx * 0.75, -0.65, 0.75));
        setDragTarget("ParamKneeL", clamp(-ny * 0.85, -0.4, 0.85));
        setDragTarget("ParamAnkleL", clamp(nx * 0.5 + ny * 0.35, -0.65, 0.65));
        setDragTarget("ParamBodyLean", clamp(-nx * 0.25, -0.4, 0.4));
        break;
      case "legR":
        setDragTarget("ParamHipR", clamp(-nx * 0.75, -0.65, 0.75));
        setDragTarget("ParamKneeR", clamp(-ny * 0.85, -0.4, 0.85));
        setDragTarget("ParamAnkleR", clamp(-nx * 0.5 + ny * 0.35, -0.65, 0.65));
        setDragTarget("ParamBodyLean", clamp(-nx * 0.25, -0.4, 0.4));
        break;
      case "body":
        setDragTarget("ParamBodyLean", clamp(nx * 0.75, -0.8, 0.8));
        setDragTarget("ParamBodyAngleX", clamp(nx * 7, -8, 8));
        setDragTarget("ParamBodyAngleZ", clamp(nx * 5, -6, 6));
        setDragTarget("ParamBodyAngleY", clamp(-ny * 4.5, -5, 5));
        setDragTarget("ParamAngleZ", clamp(-nx * 4, -8, 8));
        break;
    }
  };
  const motions = lingActions.map((action) => action.group);
  const expressions = ["微笑", "惊讶", "难过", "生气"];
  const actionButtons = root.querySelectorAll<HTMLButtonElement>(
    '[data-ling-action]:not([data-ling-action="close"])',
  );

  const persist = () => {
    try {
      localStorage.setItem(
        preferenceKey,
        JSON.stringify({ open, position, zoom, preset: preset.id }),
      );
    } catch {
      /* Storage may be disabled. */
    }
  };
  const setPosition = (x: number, y: number) => {
    const rect = root.getBoundingClientRect();
    position = {
      x: Math.max(0, Math.min(innerWidth - rect.width, x)),
      y: Math.max(0, Math.min(innerHeight - rect.height, y)),
    };
    root.style.left = `${position.x}px`;
    root.style.top = `${position.y}px`;
    root.style.bottom = "auto";
    alignSettings();
  };
  const applyFloatingSize = () => {
    const mobile = innerWidth <= 760;
    const width = mobile ? 190 : 250;
    const height = mobile ? Math.min(300, innerHeight * 0.55) : 400;
    const effective = Math.min(
      zoom,
      (innerWidth - 16) / width,
      (innerHeight - 140) / height,
    );
    root.style.width = `${width * effective}px`;
    view.style.height = `${height * effective}px`;
    root.dataset.zoom = String(effective);
    zoomOutput.value = `${Math.round(effective * 100)}%`;
  };
  const fit = () => {
    if (!showcasing) applyFloatingSize();
    else zoomOutput.value = `${Math.round(showcaseZoom * 100)}%`;
    if (app && model && open) {
      const { width, height } = view.getBoundingClientRect();
      if (width && height) {
        app.renderer.resize(width, height);
        const baseScale =
          Math.min(
            width / model.internalModel.width,
            height / model.internalModel.height,
          ) * (showcasing ? 1 : 1.12);
        model.scale.set(baseScale * (showcasing ? showcaseZoom : 1));
        model.anchor.set(0.5, showcasing ? 0.5 : 1);
        model.position.set(width / 2, showcasing ? height / 2 : height - 2);
        if (showcasing && showcaseFace) {
          // Zoom around the face, with room above it for the fox ears.
          const offsetX = (showcaseFace.x - model.pivot.x) * baseScale;
          const offsetY = (showcaseFace.y - model.pivot.y) * baseScale;
          const faceY = height / 2 + offsetY;
          const headroom =
            Math.max(0, height * 0.28 - faceY) *
            Math.min(1, Math.max(0, showcaseZoom - 1));
          model.position.set(
            width / 2 + (1 - showcaseZoom) * offsetX,
            height / 2 + (1 - showcaseZoom) * offsetY + headroom,
          );
        }
        app.renderer.render(app.stage);
      }
    }
    if (position && !showcasing) setPosition(position.x, position.y);
    alignSettings();
  };
  const changeZoom = (next: number) => {
    const current = showcasing ? showcaseZoom : zoom;
    const target = Math.max(0.65, Math.min(showcasing ? 2 : 2.4, next));
    if (Math.abs(target - current) < 0.001) return;
    const box = root.getBoundingClientRect();
    if (showcasing) showcaseZoom = target;
    else zoom = target;
    fit();
    if (position && !showcasing)
      setPosition(box.left, box.bottom - root.getBoundingClientRect().height);
    persist();
  };
  const enterShowcase = () => {
    if (!model || !open || showcasing || disposed) return;
    restoreFocus = document.activeElement as HTMLElement;
    previousOverflow = document.body.style.overflow;
    showcasing = true;
    showcaseZoom = 1;
    const internal = model.internalModel;
    const head = internal.hitAreas.Head;
    if (head) {
      const bounds = internal.getDrawableBounds(head.index, {});
      showcaseFace = internal.localTransform.apply({
        x: bounds.x + bounds.width / 2,
        y: bounds.y + bounds.height / 2,
      });
    } else {
      showcaseFace = { x: internal.width / 2, y: internal.height * 0.18 };
    }
    root.dataset.showcase = "true";
    showcaseButton.textContent = "返回伴读";
    showcaseButton.title = "退出橱窗";
    view.style.height = "";
    drag.hidden = true;
    dialogMount.append(stage);
    dialog.showModal();
    document.body.style.overflow = "hidden";
    fit();
  };

  // Test the actual drawable meshes, not the transparent canvas rectangle.
  const pickModelPart = (clientX: number, clientY: number): DragPart | null => {
    if (!model || !open || !modelPoint) return null;
    const box = canvas.getBoundingClientRect();
    if (
      clientX < box.left ||
      clientX > box.right ||
      clientY < box.top ||
      clientY > box.bottom
    )
      return null;
    modelPoint.set(clientX - box.left, clientY - box.top);
    model.toModelPosition(modelPoint, modelPoint);
    const x = modelPoint.x,
      y = modelPoint.y;
    const internal = model.internalModel,
      core = internal.coreModel;
    const ids: string[] = core._model.drawables.ids;
    for (let i = core.getDrawableCount() - 1; i >= 0; i--) {
      if (core.getDrawableOpacity(i) < 0.05) continue;
      const bounds = internal.getDrawableBounds(i, {});
      if (
        x < bounds.x ||
        x > bounds.x + bounds.width ||
        y < bounds.y ||
        y > bounds.y + bounds.height
      )
        continue;
      const vertices = internal.getDrawableVertices(i);
      const indices = core.getDrawableVertexIndices(i);
      for (let k = 0; k < indices.length; k += 3) {
        const a = indices[k] * 2,
          b = indices[k + 1] * 2,
          c = indices[k + 2] * 2;
        const side = (u: number, v: number) =>
          (x - vertices[v]) * (vertices[u + 1] - vertices[v + 1]) -
          (vertices[u] - vertices[v]) * (y - vertices[v + 1]);
        const ab = side(a, b),
          bc = side(b, c),
          ca = side(c, a);
        if (
          Math.abs(
            (vertices[b] - vertices[a]) * (vertices[c + 1] - vertices[a + 1]) -
              (vertices[c] - vertices[a]) * (vertices[b + 1] - vertices[a + 1]),
          ) < 0.00001
        )
          continue;
        if (!((ab < 0 || bc < 0 || ca < 0) && (ab > 0 || bc > 0 || ca > 0)))
          return classifyDrawable(ids[i] ?? "");
      }
    }
    return null;
  };
  const overModel = (clientX: number, clientY: number) =>
    pickModelPart(clientX, clientY) !== null;
  document.addEventListener(
    "wheel",
    (event) => {
      if (
        event.ctrlKey ||
        event.metaKey ||
        event.deltaY === 0 ||
        !event.cancelable ||
        !overModel(event.clientX, event.clientY)
      )
        return;
      if (
        (event.target as Element)?.closest(
          "button,input,textarea,select,summary",
        )
      )
        return;
      event.preventDefault();
      const delta =
        event.deltaY *
        (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1);
      changeZoom(
        (showcasing ? showcaseZoom : zoom) *
          Math.exp(-Math.max(-160, Math.min(160, delta)) * 0.0015),
      );
    },
    { signal, passive: false, capture: true },
  );
  document.addEventListener(
    "dblclick",
    (event) => {
      if (
        showcasing ||
        (event.target as Element)?.closest(
          "a,button,input,textarea,select,summary,[contenteditable]",
        ) ||
        !overModel(event.clientX, event.clientY)
      )
        return;
      event.preventDefault();
      getSelection()?.removeAllRanges();
      enterShowcase();
    },
    { signal },
  );

  const updateRunning = () => {
    if (!app) return;
    if (open && !paused && !document.hidden && !disposed) app.start();
    else app.stop();
  };
  const interact = async (group?: string) => {
    if (!model || paused || !open || performance.now() - lastInteraction < 700)
      return;
    lastInteraction = performance.now();
    idleRemaining = 18 + Math.random() * 6;
    const motion = group ?? motions[interactionIndex++ % motions.length];
    const label =
      lingActions.find((action) => action.group === motion)?.label ?? "互动";
    try {
      const started = await model.motion(motion, 0, 3);
      actionStatus.value = started
        ? `正在${label}，结束后返回待机。`
        : "动作未就绪，请重试。";
    } catch (error) {
      actionStatus.value = "动作未能加载，请重试。";
      console.warn("Ling motion failed", error);
    }
  };
  const choosePreset = async (id: string, reset = false) => {
    preset = lingPresets.find((item) => item.id === id) ?? lingPresets[0];
    presetSelect.value = preset.id;
    root.dataset.preset = preset.id;
    persist();
    if (!model) return;
    const manager = model.internalModel.motionManager;
    manager.groups.idle = preset.group;
    manager.stopAllMotions();
    if (reset) {
      manager.expressionManager?.resetExpression();
      expressionIndex = -1;
      expressionButton.textContent = "表情";
    }
    try {
      await model.motion(preset.group, nextIdle(preset.group), 3);
      actionStatus.value = `${preset.label} · 已记住`;
      if (paused) {
        model.update(16);
        app.renderer.render(app.stage);
      }
    } catch (error) {
      actionStatus.value = "待机未能加载，请重试。";
      console.warn("Ling idle failed", error);
    }
  };
  const create = async () => {
    root.dataset.state = "loading";
    poster.hidden = false;
    notice.hidden = false;
    notice.textContent = "泠正在过来…";
    retry.hidden = true;
    try {
      await loadCore(base);
      const PIXI = await import("pixi.js");
      const { Live2DModel, Cubism4ModelSettings } = await import(
        "pixi-live2d-display/cubism4"
      );
      if (disposed) return;
      Live2DModel.registerTicker(PIXI.Ticker);
      modelPoint = new PIXI.Point();
      app = new PIXI.Application({
        view: canvas,
        width: 200,
        height: 330,
        backgroundAlpha: 0,
        antialias: true,
        autoDensity: true,
        resolution: Math.min(devicePixelRatio || 1, 1.5),
        autoStart: false,
        sharedTicker: false,
      });
      app.ticker.maxFPS = 30;
      const cached = await loadCachedModelSource(base, Cubism4ModelSettings);
      if (disposed) {
        cached.revoke();
        return;
      }
      revokeCachedUrls();
      revokeCachedUrls = cached.revoke;
      const loaded = await Live2DModel.from(cached.source, {
        autoInteract: false,
        autoUpdate: false,
        idleMotionGroup: preset.group,
      });
      if (disposed) {
        loaded.destroy();
        return;
      }
      model = loaded;
      app.stage.addChild(model);
      // The SDK's generic head/body breathing obscures authored preset differences.
      model.internalModel.breath.setParameters([]);
      const manager = model.internalModel.motionManager;
      const randomMotion = manager.startRandomMotion.bind(manager);
      manager.startRandomMotion = (group: string, priority: number) => {
        if (lingPresets.some((item) => item.group === group))
          return manager.startMotion(group, nextIdle(group), priority);
        return randomMotion(group, priority);
      };
      // Clamp and slew-limit the final values after gaze, motions, expressions and physics.
      const core = model.internalModel.coreModel;
      const parameters = core._model.parameters;
      const limits = parameters.ids
        .map((id: string, index: number) => {
          const limit =
            lingLimits[id] ??
            (/^ParamSwing|^ParamHair|^ParamOuterHair|^ParamFringe/.test(id)
              ? [-0.3, 0.3, 1.2]
              : undefined);
          return limit ? { id, index, limit } : null;
        })
        .filter(Boolean);
      const parameterIndex = new Map<string, number>();
      parameters.ids.forEach((id: string, index: number) =>
        parameterIndex.set(id, index),
      );
      model.internalModel.on("beforeModelUpdate", () => {
        // Apply interactive body-part drag offsets, slowly easing back to neutral on release.
        if (dragOffsets.size > 0) {
          const followFactor = Math.min(1, frameDelta * 12);
          const returnDecay = Math.exp(-frameDelta * 1.8);
          for (const [id, current] of dragOffsets) {
            const target = dragTargets.get(id);
            let next: number;
            if (target !== undefined) {
              next = current + (target - current) * followFactor;
            } else {
              next = current * returnDecay;
              if (Math.abs(next) < 0.001) {
                dragOffsets.delete(id);
                continue;
              }
            }
            dragOffsets.set(id, next);
            const idx = parameterIndex.get(id);
            if (idx !== undefined) {
              parameters.values[idx] =
                (Number.isFinite(parameters.values[idx])
                  ? parameters.values[idx]
                  : parameters.defaultValues[idx]) + next;
            }
          }
        }
        for (const {
          id,
          index,
          limit: [min, max, rate],
        } of limits) {
          const raw = parameters.values[index];
          let value = Math.max(
            min,
            Math.min(
              max,
              Number.isFinite(raw) ? raw : parameters.defaultValues[index],
            ),
          );
          const last = lastParameters.get(id);
          if (last !== undefined)
            value = Math.max(
              last - rate * frameDelta,
              Math.min(last + rate * frameDelta, value),
            );
          parameters.values[index] = value;
          lastParameters.set(id, value);
        }
      });
      // v24 natively drives legs (ParamHip/Knee/Ankle), forearms (ParamTurn), and waist ribbons.
      app.ticker.add(
        () => {
          model.internalModel.focusController.focus(
            pointerTarget.x * preset.follow,
            pointerTarget.y * preset.follow,
          );
          const delta = Math.min(app.ticker.deltaMS, 50);
          frameDelta = delta / 1000;
          model.update(delta);
          idleRemaining -= frameDelta;
          if (idleRemaining <= 0 && !idlePending) {
            idlePending = true;
            const group = preset.group;
            void model
              .motion(group, nextIdle(group), 3)
              .catch((error: unknown) =>
                console.warn("Ling idle rotation failed", error),
              )
              .finally(() => {
                idlePending = false;
              });
          }
        },
        undefined,
        PIXI.UPDATE_PRIORITY.HIGH,
      );
      root.dataset.state = "ready";
      poster.hidden = true;
      notice.hidden = true;
      actionButtons.forEach((button) => (button.disabled = false));
      presetSelect.disabled = false;
      actionSelect.disabled = false;
      root.dataset.preset = preset.id;
      fit();
      model.update(0);
      app.renderer.render(app.stage);
      updateRunning();
    } catch (error) {
      console.warn("Ling Live2D could not start", error);
      model = undefined;
      if (app) {
        app.destroy(false, {
          children: true,
          texture: true,
          baseTexture: true,
        });
        app = undefined;
      }
      if (disposed) return;
      root.dataset.state = "error";
      notice.textContent = "泠还没能出来，再试一次吧。";
      poster.hidden = false;
      notice.hidden = false;
      retry.hidden = false;
      actionButtons.forEach((button) => (button.disabled = true));
      presetSelect.disabled = true;
      actionSelect.disabled = true;
    }
  };
  const show = async (remember = true) => {
    if (remember) automaticCanceled = true;
    open = true;
    stage.hidden = false;
    launcher.hidden = true;
    launcher.setAttribute("aria-expanded", "true");
    if (position) setPosition(position.x, position.y);
    if (remember) persist();
    if (!model && !pending)
      pending = create().finally(() => {
        pending = undefined;
      });
    if (pending) await pending;
    fit();
    updateRunning();
  };
  const hide = () => {
    if (showcasing) dialog.close();
    automaticCanceled = true;
    open = false;
    stage.hidden = true;
    launcher.hidden = false;
    launcher.setAttribute("aria-expanded", "false");
    updateRunning();
    persist();
    launcher.focus({ preventScroll: true });
  };
  root
    .querySelector('[data-ling-action="zoom-in"]')!
    .addEventListener(
      "click",
      () => changeZoom((showcasing ? showcaseZoom : zoom) * 1.15),
      { signal },
    );
  root
    .querySelector('[data-ling-action="zoom-out"]')!
    .addEventListener(
      "click",
      () => changeZoom((showcasing ? showcaseZoom : zoom) / 1.15),
      { signal },
    );
  root
    .querySelector('[data-ling-action="zoom-reset"]')!
    .addEventListener("click", () => changeZoom(1), { signal });
  showcaseButton.addEventListener(
    "click",
    () => {
      if (showcasing) dialog.close();
      else enterShowcase();
    },
    { signal },
  );
  dialog
    .querySelector(".ling-showcase-close")!
    .addEventListener("click", () => dialog.close(), { signal });
  dialog.addEventListener(
    "click",
    (event) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      )
        dialog.close();
    },
    { signal },
  );
  dialog.addEventListener(
    "close",
    () => {
      if (!showcasing) return;
      showcasing = false;
      root.dataset.showcase = "false";
      root.insertBefore(stage, launcher);
      drag.hidden = false;
      showcaseButton.textContent = "橱窗 ↗";
      showcaseButton.title = "双击身体也可进入橱窗";
      document.body.style.overflow = previousOverflow;
      fit();
      if (open)
        (restoreFocus?.isConnected && restoreFocus !== document.body
          ? restoreFocus
          : showcaseButton
        ).focus({ preventScroll: true });
    },
    { signal },
  );
  settings.addEventListener("toggle", alignSettings, { signal });
  settingsPanel.querySelector(".ling-live2d-settings-close")!.addEventListener(
    "click",
    () => {
      settings.open = false;
      settings.querySelector("summary")!.focus({ preventScroll: true });
    },
    { signal },
  );
  presetSelect.addEventListener(
    "change",
    () => {
      void choosePreset(presetSelect.value);
    },
    { signal },
  );
  root.querySelector('[data-ling-action="play"]')!.addEventListener(
    "click",
    () => {
      void interact(actionSelect.value);
    },
    { signal },
  );
  root.querySelector('[data-ling-action="reset-preset"]')!.addEventListener(
    "click",
    () => {
      void choosePreset("soft", true);
    },
    { signal },
  );
  launcher.addEventListener(
    "click",
    () => {
      void show();
    },
    { signal },
  );
  retry.addEventListener(
    "click",
    () => {
      void show();
    },
    { signal },
  );
  root
    .querySelector('[data-ling-action="close"]')!
    .addEventListener("click", hide, { signal });
  root
    .querySelector('[data-ling-action="motion"]')!
    .addEventListener("click", () => interact(), { signal });
  root.querySelector('[data-ling-action="expression"]')!.addEventListener(
    "click",
    () => {
      if (!model) return;
      expressionIndex = (expressionIndex + 1) % (expressions.length + 1);
      const button = expressionButton;
      if (expressionIndex === expressions.length) {
        model.internalModel.motionManager.expressionManager.resetExpression();
        button.textContent = "表情";
      } else {
        model
          .expression(expressions[expressionIndex])
          .catch((error: unknown) =>
            console.warn("Ling expression failed", error),
          );
        button.textContent = expressions[expressionIndex];
      }
      if (paused) {
        model.update(16);
        app.renderer.render(app.stage);
      }
    },
    { signal },
  );
  pause.addEventListener(
    "click",
    () => {
      paused = !paused;
      pause.textContent = paused ? "继续" : "暂停";
      pause.title = paused ? "继续动作" : "暂停动作";
      pause.setAttribute("aria-pressed", String(paused));
      updateRunning();
    },
    { signal },
  );
  document.addEventListener(
    "pointermove",
    (event) => {
      if (!model || !open) return;
      if (partDrag?.id === event.pointerId) {
        const dx = event.clientX - partDrag.startX;
        const dy = event.clientY - partDrag.startY;
        if (!partDrag.active && Math.hypot(dx, dy) >= 6) {
          partDrag.active = true;
          document.body.classList.add("is-ling-dragging");
          root.dataset.draggingPart = partDrag.part;
          actionStatus.value = `正在拖动${partLabels[partDrag.part]}，松手后会慢慢回正。`;
        }
        if (partDrag.active) {
          if (event.cancelable) event.preventDefault();
          updatePartDragTargets(
            partDrag.part,
            dx / partDrag.scale,
            dy / partDrag.scale,
          );
          return;
        }
      }
      const onBody =
        event.pointerType !== "touch" &&
        overModel(event.clientX, event.clientY);
      canvas.classList.toggle("is-interactive", onBody);
      root.dataset.modelHover = String(onBody);
      if (paused || event.pointerType === "touch") return;
      const box = canvas.getBoundingClientRect();
      pointerTarget = {
        x: Math.max(
          -0.4,
          Math.min(
            0.4,
            ((event.clientX - (box.left + box.width / 2)) / innerWidth) * 0.8,
          ),
        ),
        y: Math.max(
          -0.25,
          Math.min(
            0.25,
            ((box.top + box.height * 0.28 - event.clientY) / innerHeight) * 0.6,
          ),
        ),
      };
    },
    { signal, passive: false },
  );
  document.addEventListener(
    "pointerleave",
    () => {
      pointerTarget = { x: 0, y: 0 };
      canvas.classList.remove("is-interactive");
      root.dataset.modelHover = "false";
    },
    { signal },
  );
  document.addEventListener(
    "pointerdown",
    (event) => {
      if (
        !model ||
        !open ||
        paused ||
        (event.pointerType === "mouse" && event.button !== 0) ||
        (event.target as Element)?.closest(
          "a,button,input,textarea,select,summary,[contenteditable]",
        )
      )
        return;
      const rect = canvas.getBoundingClientRect();
      if (
        event.clientX < rect.left ||
        event.clientX > rect.right ||
        event.clientY < rect.top ||
        event.clientY > rect.bottom
      )
        return;
      const part = pickModelPart(event.clientX, event.clientY);
      if (!part) return;
      partDrag = {
        id: event.pointerId,
        part,
        startX: event.clientX,
        startY: event.clientY,
        scale: Math.max(60, rect.height * 0.24),
        active: false,
      };
    },
    { signal },
  );
  const finishPartDrag = (event: PointerEvent, canceled = false) => {
    if (!partDrag || partDrag.id !== event.pointerId) return;
    const current = partDrag;
    partDrag = undefined;
    dragTargets.clear();
    document.body.classList.remove("is-ling-dragging");
    delete root.dataset.draggingPart;
    if (current.active) {
      actionStatus.value = `${partLabels[current.part]}正在慢慢回正…`;
      return;
    }
    if (canceled || !model || !open || paused) return;
    const rect = canvas.getBoundingClientRect();
    const hits = model.hitTest(
      event.clientX - rect.left,
      event.clientY - rect.top,
    );
    const hitMotions: Record<string, string> = {
      Head: "TapHead",
      EarLeft: "TapEarLeft",
      EarRight: "TapEarRight",
      EyeLeft: "TapEyeLeft",
      EyeRight: "TapEyeRight",
    };
    const hit = ["EyeLeft", "EyeRight", "EarLeft", "EarRight", "Head"].find(
      (name) => hits.includes(name),
    );
    if (hit) interact(hitMotions[hit]);
  };
  document.addEventListener("pointerup", (event) => finishPartDrag(event), {
    signal,
  });
  document.addEventListener(
    "pointercancel",
    (event) => finishPartDrag(event, true),
    { signal },
  );
  drag.addEventListener(
    "pointerdown",
    (event) => {
      if (event.button !== 0) return;
      const box = root.getBoundingClientRect();
      dragging = {
        id: event.pointerId,
        x: event.clientX,
        y: event.clientY,
        left: box.left,
        top: box.top,
      };
      drag.setPointerCapture(event.pointerId);
      event.preventDefault();
    },
    { signal },
  );
  drag.addEventListener(
    "pointermove",
    (event) => {
      if (dragging?.id === event.pointerId)
        setPosition(
          dragging.left + event.clientX - dragging.x,
          dragging.top + event.clientY - dragging.y,
        );
    },
    { signal },
  );
  const endDrag = () => {
    dragging = undefined;
    persist();
  };
  drag.addEventListener("pointerup", endDrag, { signal });
  drag.addEventListener("pointercancel", endDrag, { signal });
  drag.addEventListener(
    "keydown",
    (event) => {
      const offsets: Record<string, [number, number]> = {
        ArrowLeft: [-1, 0],
        ArrowRight: [1, 0],
        ArrowUp: [0, -1],
        ArrowDown: [0, 1],
      };
      if (!offsets[event.key]) return;
      event.preventDefault();
      const box = root.getBoundingClientRect();
      const [x, y] = offsets[event.key];
      setPosition(
        box.left + x * (event.shiftKey ? 40 : 10),
        box.top + y * (event.shiftKey ? 40 : 10),
      );
      persist();
    },
    { signal },
  );
  const resize = new ResizeObserver(fit);
  resize.observe(view);
  window.addEventListener("resize", fit, { signal, passive: true });
  document.addEventListener("visibilitychange", updateRunning, { signal });
  document.addEventListener(
    "astro:before-swap",
    () => {
      partDrag = undefined;
      dragTargets.clear();
      document.body.classList.remove("is-ling-dragging");
      delete root.dataset.draggingPart;
      if (showcasing) dialog.close();
    },
    { signal },
  );
  window.addEventListener(
    "pagehide",
    (event) => {
      app?.stop();
      if (event.persisted) return;
      disposed = true;
      abort.abort();
      resize.disconnect();
      app?.destroy(false, { children: true, texture: true, baseTexture: true });
      app = undefined;
      model = undefined;
      revokeCachedUrls();
      revokeCachedUrls = () => {};
    },
    { signal },
  );
  window.addEventListener("pageshow", updateRunning, { signal });
  let saved:
    | {
        open?: boolean;
        position?: { x: number; y: number };
        zoom?: number;
        preset?: string;
      }
    | undefined;
  try {
    saved =
      JSON.parse(localStorage.getItem(preferenceKey) ?? "null") ?? undefined;
  } catch {
    /* Defaults work without storage. */
  }
  if (
    Number.isFinite(saved?.position?.x) &&
    Number.isFinite(saved?.position?.y)
  )
    position = saved!.position;
  if (typeof saved?.zoom === "number" && Number.isFinite(saved.zoom))
    zoom = Math.max(0.65, Math.min(2.4, saved.zoom));
  preset =
    lingPresets.find((item) => item.id === saved?.preset) ?? lingPresets[0];
  presetSelect.value = preset.id;
  root.dataset.preset = preset.id;
  const automatic =
    matchMedia("(min-width: 1280px) and (hover: hover) and (pointer: fine)")
      .matches &&
    !matchMedia("(prefers-reduced-motion: reduce)").matches &&
    !(navigator as any).connection?.saveData;
  if (saved?.open === true || (saved?.open !== false && automatic)) {
    const start = () => {
      if (!disposed && !open && !automaticCanceled) void show(false);
    };
    if ("requestIdleCallback" in window)
      window.requestIdleCallback(start, { timeout: 1800 });
    else setTimeout(start, 600);
  }
}
