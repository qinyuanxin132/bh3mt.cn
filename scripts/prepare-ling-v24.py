"""Copy unmodified v24 desktop resources and build natural swaying idles + full-body actions for Ling v24."""
import hashlib
import json
import math
import shutil
from pathlib import Path

SOURCE_DIR = Path('/run/media/qinyuanxin132/软件/desktop/Ling_EX_v24')
ROOT = Path(__file__).resolve().parent.parent / 'public/live2d/ling-v24'


def copy_originals():
    ROOT.mkdir(parents=True, exist_ok=True)
    for sub in ('textures', 'expressions', 'motions'):
        (ROOT / sub).mkdir(parents=True, exist_ok=True)

    for fname in ('Ling.moc3', 'Ling.physics3.json', 'Ling.cdi3.json'):
        shutil.copy2(SOURCE_DIR / fname, ROOT / fname)

    for folder in ('textures', 'expressions', 'motions'):
        for src in sorted((SOURCE_DIR / folder).iterdir()):
            if src.is_file():
                shutil.copy2(src, ROOT / folder / src.name)


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def save(name, data):
    (ROOT / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )


def scale_values(curve_obj, fn):
    a = curve_obj['Segments']
    a[1] = round(fn(a[1]), 7)
    i = 2
    while i < len(a):
        size = 7 if a[i] == 1 else 3
        for j in range(i + 2, i + size, 2):
            a[j] = round(fn(a[j]), 7)
        i += size


def bezier_curve(pid, keyframes):
    """Build a smooth cubic ease-in-out Bezier curve from [(t, value), ...]."""
    assert len(keyframes) >= 2
    segments = [round(keyframes[0][0], 6), round(keyframes[0][1], 6)]
    for (t0, v0), (t1, v1) in zip(keyframes, keyframes[1:]):
        dt = t1 - t0
        segments += [
            1,
            round(t0 + dt / 3.0, 6),
            round(v0, 6),
            round(t0 + 2.0 * dt / 3.0, 6),
            round(v1, 6),
            round(t1, 6),
            round(v1, 6),
        ]
    return {'Target': 'Parameter', 'Id': pid, 'Segments': segments}


def sway_curve(pid, duration, center, amp, period, phase=0.0, harmonic=0.0, step=0.5):
    """Smooth organic sway curve sampled cleanly across [0, duration]."""
    steps = int(round(duration / step))
    points = []
    for idx in range(steps + 1):
        t = idx * step
        ang = 2.0 * math.pi * t / period + phase
        val = center + amp * (
            math.sin(ang) + harmonic * math.sin(2.0 * ang + 0.65)
        ) / (1.0 + abs(harmonic))
        points.append((round(t, 6), round(val, 6)))
    segments = [points[0][0], points[0][1]]
    for t, v in points[1:]:
        segments += [0, t, v]
    return {'Target': 'Parameter', 'Id': pid, 'Segments': segments}


def blink_curve(pid, duration, lid, times):
    segments = [0.0, lid]
    for t in times:
        segments += [
            0, round(t, 3), lid,
            0, round(t + 0.12, 3), 0.04,
            0, round(t + 0.22, 3), 0.04,
            0, round(t + 0.38, 3), lid,
        ]
    segments += [0, float(duration), lid]
    return {'Target': 'Parameter', 'Id': pid, 'Segments': segments}


def ear_twitch_curve(pid, duration, twitches):
    """Mostly calm fox ears with occasional lively flicks."""
    kfs = [(0.0, 0.0)]
    for t, peak in twitches:
        kfs += [
            (t - 0.15, 0.0),
            (t, peak),
            (t + 0.22, -peak * 0.25),
            (t + 0.55, 0.0),
        ]
    kfs.append((float(duration), 0.0))
    return bezier_curve(pid, kfs)


def finish(d, fade_in=1.0, fade_out=1.0):
    points = segments = 0
    for c in d['Curves']:
        i = 2
        points += 1
        while i < len(c['Segments']):
            size = 7 if c['Segments'][i] == 1 else 3
            segments += 1
            points += 3 if size == 7 else 1
            i += size
    d['Meta'].update(
        CurveCount=len(d['Curves']),
        TotalSegmentCount=segments,
        TotalPointCount=points,
        Loop=False,
    )
    d['FadeInTime'] = fade_in
    d['FadeOutTime'] = fade_out
    return d


def make_motion(duration, curves, fade_in=0.45, fade_out=0.55):
    return finish(
        {
            'Version': 3,
            'Meta': {
                'Duration': duration,
                'Fps': 60,
                'Loop': False,
                'AreBeziersRestricted': True,
                'CurveCount': 0,
                'TotalSegmentCount': 0,
                'TotalPointCount': 0,
                'UserDataCount': 0,
                'TotalUserDataSize': 0,
            },
            'Curves': curves,
        },
        fade_in=fade_in,
        fade_out=fade_out,
    )


def build_motions():
    # Clean previously generated web-*.motion3.json files before rebuilding.
    for old in (ROOT / 'motions').glob('web-*.motion3.json'):
        old.unlink()

    # ------------------------------------------------------------------
    # 1. Six natural standing sway idle presets (3 variants each).
    # Arms stay naturally relaxed at her sides (no circling / T-posing!).
    # ------------------------------------------------------------------
    profiles = {
        'soft': dict(
            sway=0.34, body_x=2.2, body_z=1.7, head_x=2.6, head_y=0.0, head_z=2.0,
            hip=0.11, knee=0.07, arm_pendulum=0.04, arm_breath=0.025,
            period=10.0, ear=0.28, lid=1.0,
        ),
        'reading': dict(
            sway=0.18, body_x=1.1, body_z=0.9, head_x=1.4, head_y=-2.5, head_z=1.0,
            hip=0.06, knee=0.04, arm_pendulum=0.02, arm_breath=0.018,
            period=12.0, ear=0.18, lid=0.96, eye_y=-0.18,
        ),
        'focus': dict(
            sway=0.16, body_x=1.0, body_z=0.8, head_x=1.2, head_y=-1.2, head_z=0.9,
            hip=0.05, knee=0.03, arm_pendulum=0.018, arm_breath=0.015,
            period=13.0, ear=0.20, lid=1.0, eye_y=-0.08,
        ),
        'rest': dict(
            sway=0.26, body_x=1.5, body_z=1.5, head_x=1.6, head_y=-1.8, head_z=2.4,
            hip=0.08, knee=0.05, arm_pendulum=0.025, arm_breath=0.02,
            period=14.0, ear=0.16, lid=0.76,
        ),
        'greet': dict(
            sway=0.40, body_x=2.8, body_z=2.1, head_x=3.4, head_y=0.6, head_z=2.5,
            hip=0.14, knee=0.09, arm_pendulum=0.055, arm_breath=0.03,
            period=8.0, ear=0.36, lid=1.0,
        ),
        'display': dict(
            sway=0.52, body_x=3.6, body_z=2.6, head_x=4.4, head_y=0.2, head_z=2.8,
            hip=0.20, knee=0.14, arm_pendulum=0.07, arm_breath=0.035,
            period=9.0, ear=0.34, lid=1.0,
        ),
    }

    for name, p in profiles.items():
        for variant in range(3):
            duration = 24
            side = 1.0 if variant != 1 else -1.0
            period = p['period'] + variant * 1.5
            phase = 0.0 if variant == 0 else (math.pi if variant == 1 else math.pi * 0.4)
            head_lag = -0.55  # Head follows torso sway with gentle inertia

            curves = [
                # Natural breathing
                sway_curve('ParamBreath', duration, 0.36, 0.22, 5.2 + variant * 0.4, 0.0),
                # Torso standing weight sway (asymmetric organic rhythm)
                sway_curve('ParamBodyLean', duration, 0.0, p['sway'], period, phase, harmonic=0.16),
                sway_curve('ParamBodyAngleX', duration, side * 0.5, p['body_x'], period, phase + 0.15, harmonic=0.12),
                sway_curve('ParamBodyAngleY', duration, 0.0, 0.65, 5.2 + variant * 0.4, -0.3),
                sway_curve('ParamBodyAngleZ', duration, 0.0, p['body_z'], period, phase + 0.25, harmonic=0.14),
                # Head & gaze gentle delayed follow
                sway_curve('ParamAngleX', duration, side * 0.9, p['head_x'], period, phase + head_lag, harmonic=0.15),
                sway_curve('ParamAngleY', duration, p['head_y'], 0.65, 5.2 + variant * 0.4, -0.5),
                sway_curve('ParamAngleZ', duration, side * 0.6, p['head_z'], period, phase + head_lag * 0.8),
                sway_curve('ParamEyeBallX', duration, 0.0, 0.08, period, phase + head_lag),
                sway_curve('ParamEyeBallY', duration, p.get('eye_y', 0.0), 0.03, period, 0.0),
                # Relaxed arms hanging naturally at her sides — subtle pendulum follow only, ZERO circling!
                sway_curve('ParamWristLX', duration, 0.0, p['arm_pendulum'], period, phase - 0.35),
                sway_curve('ParamWristRX', duration, 0.0, -p['arm_pendulum'], period, phase - 0.35),
                sway_curve('ParamWristLY', duration, 0.0, p['arm_breath'], 5.2 + variant * 0.4, -0.2),
                sway_curve('ParamWristRY', duration, 0.0, p['arm_breath'], 5.2 + variant * 0.4, -0.2),
                sway_curve('ParamWristLZ', duration, 0.0, 0.05, period, phase - 0.5),
                sway_curve('ParamWristRZ', duration, 0.0, -0.05, period, phase - 0.5),
                sway_curve('ParamTurnL', duration, 0.0, 0.06, period, phase - 0.4),
                sway_curve('ParamTurnR', duration, 0.0, -0.06, period, phase - 0.4),
                # Coordinated lower-body weight shift (hip/knee/ankle respond together to body lean)
                sway_curve('ParamHipL', duration, 0.0, p['hip'], period, phase),
                sway_curve('ParamHipR', duration, 0.0, -p['hip'], period, phase),
                sway_curve('ParamKneeL', duration, p['knee'] * 0.45, p['knee'] * 0.55, period, phase + 0.2),
                sway_curve('ParamKneeR', duration, p['knee'] * 0.45, -p['knee'] * 0.55, period, phase + 0.2),
                sway_curve('ParamAnkleL', duration, 0.0, p['hip'] * 0.65, period, phase - 0.15),
                sway_curve('ParamAnkleR', duration, 0.0, -p['hip'] * 0.65, period, phase - 0.15),
                # Occasional natural fox-ear twitches
                ear_twitch_curve('ParamFoxEarPoseL', duration, [(5.5 + variant * 1.4, p['ear']), (16.2 + variant * 0.9, p['ear'] * 0.75)]),
                ear_twitch_curve('ParamFoxEarPoseR', duration, [(10.8 + variant * 1.1, p['ear'] * 0.85), (19.6 + variant * 0.7, p['ear'] * 0.65)]),
                # Staggered natural blinks
                blink_curve('ParamEyeLOpen', duration, p['lid'], [3.2 + variant, 9.6 + variant * 0.8, 16.4 + variant * 1.1, 21.2 + variant * 0.5]),
                blink_curve('ParamEyeROpen', duration, p['lid'], [3.2 + variant, 9.6 + variant * 0.8, 16.4 + variant * 1.1, 21.2 + variant * 0.5]),
            ]
            save(f'motions/web-idle-{name}-{variant}.motion3.json', make_motion(duration, curves, fade_in=1.1, fade_out=1.1))

    # ------------------------------------------------------------------
    # 2. Original desktop hit-area reactions (head, ears, eyes) — gently refined
    # ------------------------------------------------------------------
    for src, name in [
        ('nod_smile', 'nod'),
        ('listen_left', 'listen-left'),
        ('listen_right', 'listen-right'),
        ('wink_L', 'wink-left'),
        ('wink_R', 'wink-right'),
    ]:
        d = load(f'motions/{src}.motion3.json')
        for c in d['Curves']:
            if c['Id'].startswith('ParamAngle'):
                scale_values(c, lambda v: v * 0.7)
            elif c['Id'].startswith('ParamFoxEarPose'):
                scale_values(c, lambda v: v * 0.55)
            elif c['Id'].startswith('ParamBrow'):
                scale_values(c, lambda v: v * 0.75)
            elif c['Id'] == 'ParamMouthForm':
                scale_values(c, lambda v: v * 0.75)
        save(f'motions/web-{name}.motion3.json', finish(d, fade_in=0.35, fade_out=0.45))

    # ------------------------------------------------------------------
    # 3. Full-body expressive actions (head + torso + arms/hands + legs/knees/ankles)
    # ------------------------------------------------------------------

    # 3a. Wave (抬手招手): raise right arm, wave wrist 3 times, tilt head & smile, shift weight onto left leg
    wave_curves = [
        bezier_curve('ParamWristRY', [(0.0, 0.0), (0.9, 0.74), (3.4, 0.76), (4.4, 0.0)]),
        bezier_curve('ParamWristRX', [(0.0, 0.0), (0.9, 0.34), (1.5, 0.44), (2.1, 0.24), (2.7, 0.44), (3.3, 0.28), (4.4, 0.0)]),
        bezier_curve('ParamWristRZ', [(0.0, 0.0), (0.9, 0.15), (1.45, 0.52), (2.0, -0.42), (2.55, 0.50), (3.1, -0.35), (3.6, 0.15), (4.4, 0.0)]),
        bezier_curve('ParamTurnR', [(0.0, 0.0), (0.9, 0.18), (2.0, -0.15), (3.1, 0.18), (4.4, 0.0)]),
        bezier_curve('ParamWristLY', [(0.0, 0.0), (1.1, 0.14), (3.2, 0.12), (4.4, 0.0)]),
        bezier_curve('ParamWristLX', [(0.0, 0.0), (1.1, 0.18), (3.2, 0.16), (4.4, 0.0)]),
        bezier_curve('ParamAngleX', [(0.0, 0.0), (0.9, 6.0), (3.2, 5.0), (4.4, 0.0)]),
        bezier_curve('ParamAngleY', [(0.0, 0.0), (0.9, 3.5), (3.2, 2.5), (4.4, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (0.9, -6.5), (2.2, -5.0), (3.3, -6.0), (4.4, 0.0)]),
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (0.9, -0.38), (3.2, -0.34), (4.4, 0.0)]),
        bezier_curve('ParamBodyAngleZ', [(0.0, 0.0), (0.9, -3.0), (3.2, -2.5), (4.4, 0.0)]),
        bezier_curve('ParamHipL', [(0.0, 0.0), (0.9, 0.24), (3.2, 0.22), (4.4, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (0.9, -0.14), (3.2, -0.12), (4.4, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (0.9, 0.28), (3.2, 0.24), (4.4, 0.0)]),
        bezier_curve('ParamAnkleR', [(0.0, 0.0), (0.9, 0.22), (3.2, 0.18), (4.4, 0.0)]),
        bezier_curve('ParamMouthForm', [(0.0, 0.0), (0.7, 0.62), (3.4, 0.58), (4.4, 0.0)]),
        bezier_curve('ParamMouthOpenY', [(0.0, 0.0), (0.8, 0.22), (2.2, 0.12), (3.3, 0.18), (4.4, 0.0)]),
        bezier_curve('ParamBrowLY', [(0.0, 0.0), (0.8, 0.35), (3.4, 0.30), (4.4, 0.0)]),
        bezier_curve('ParamBrowRY', [(0.0, 0.0), (0.8, 0.35), (3.4, 0.30), (4.4, 0.0)]),
        bezier_curve('ParamFoxEarPoseL', [(0.0, 0.0), (0.7, 0.32), (1.6, 0.12), (2.8, 0.28), (4.4, 0.0)]),
        bezier_curve('ParamFoxEarPoseR', [(0.0, 0.0), (0.8, 0.36), (1.8, 0.15), (3.0, 0.30), (4.4, 0.0)]),
    ]
    save('motions/web-wave.motion3.json', make_motion(4.4, wave_curves))

    # 3b. Stretch (伸懒腰): both arms rise gracefully, palms turn, chest opens, knees dip then straighten
    stretch_curves = [
        bezier_curve('ParamWristLY', [(0.0, 0.0), (1.4, 0.82), (2.8, 0.88), (3.7, 0.35), (5.0, 0.0)]),
        bezier_curve('ParamWristRY', [(0.0, 0.0), (1.4, 0.82), (2.8, 0.88), (3.7, 0.35), (5.0, 0.0)]),
        bezier_curve('ParamWristLX', [(0.0, 0.0), (1.4, 0.45), (2.8, 0.56), (3.8, 0.22), (5.0, 0.0)]),
        bezier_curve('ParamWristRX', [(0.0, 0.0), (1.4, 0.45), (2.8, 0.56), (3.8, 0.22), (5.0, 0.0)]),
        bezier_curve('ParamWristLZ', [(0.0, 0.0), (1.4, 0.35), (2.8, 0.45), (5.0, 0.0)]),
        bezier_curve('ParamWristRZ', [(0.0, 0.0), (1.4, -0.35), (2.8, -0.45), (5.0, 0.0)]),
        bezier_curve('ParamTurnL', [(0.0, 0.0), (1.4, 0.48), (2.8, 0.58), (5.0, 0.0)]),
        bezier_curve('ParamTurnR', [(0.0, 0.0), (1.4, -0.48), (2.8, -0.58), (5.0, 0.0)]),
        bezier_curve('ParamBreath', [(0.0, 0.35), (1.6, 0.80), (2.9, 0.78), (4.1, 0.22), (5.0, 0.35)]),
        bezier_curve('ParamAngleY', [(0.0, 0.0), (1.4, 7.5), (2.8, 8.5), (4.0, -1.5), (5.0, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (1.5, 4.0), (2.8, -4.0), (5.0, 0.0)]),
        bezier_curve('ParamBodyAngleY', [(0.0, 0.0), (1.4, 3.6), (2.8, 4.0), (4.0, -1.0), (5.0, 0.0)]),
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (1.5, 0.24), (2.8, -0.24), (5.0, 0.0)]),
        bezier_curve('ParamKneeL', [(0.0, 0.0), (0.8, 0.26), (2.2, 0.02), (3.6, 0.18), (5.0, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (0.8, 0.26), (2.2, 0.02), (3.6, 0.18), (5.0, 0.0)]),
        bezier_curve('ParamHipL', [(0.0, 0.0), (1.4, 0.18), (2.8, 0.12), (5.0, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (1.4, 0.18), (2.8, 0.12), (5.0, 0.0)]),
        bezier_curve('ParamAnkleL', [(0.0, 0.0), (1.4, -0.22), (2.8, -0.22), (5.0, 0.0)]),
        bezier_curve('ParamAnkleR', [(0.0, 0.0), (1.4, -0.22), (2.8, -0.22), (5.0, 0.0)]),
        bezier_curve('ParamEyeLOpen', [(0.0, 1.0), (1.3, 0.25), (2.8, 0.20), (3.8, 1.0), (5.0, 1.0)]),
        bezier_curve('ParamEyeROpen', [(0.0, 1.0), (1.3, 0.25), (2.8, 0.20), (3.8, 1.0), (5.0, 1.0)]),
        bezier_curve('ParamMouthForm', [(0.0, 0.0), (1.5, 0.45), (3.2, 0.55), (5.0, 0.0)]),
        bezier_curve('ParamFoxEarPoseL', [(0.0, 0.0), (1.4, -0.28), (2.8, -0.22), (4.0, 0.20), (5.0, 0.0)]),
        bezier_curve('ParamFoxEarPoseR', [(0.0, 0.0), (1.4, -0.28), (2.8, -0.22), (4.0, 0.20), (5.0, 0.0)]),
    ]
    save('motions/web-stretch.motion3.json', make_motion(5.0, stretch_curves))

    # 3c. Curtsy (轻步致意): sleeves gently spread, one knee bends in a polite bow, head nods with smile
    curtsy_curves = [
        bezier_curve('ParamWristLX', [(0.0, 0.0), (1.1, 0.42), (2.7, 0.44), (4.2, 0.0)]),
        bezier_curve('ParamWristRX', [(0.0, 0.0), (1.1, 0.42), (2.7, 0.44), (4.2, 0.0)]),
        bezier_curve('ParamWristLY', [(0.0, 0.0), (1.1, 0.16), (2.7, 0.18), (4.2, 0.0)]),
        bezier_curve('ParamWristRY', [(0.0, 0.0), (1.1, 0.16), (2.7, 0.18), (4.2, 0.0)]),
        bezier_curve('ParamTurnL', [(0.0, 0.0), (1.1, 0.35), (2.7, 0.35), (4.2, 0.0)]),
        bezier_curve('ParamTurnR', [(0.0, 0.0), (1.1, -0.35), (2.7, -0.35), (4.2, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (1.1, 0.44), (2.7, 0.42), (4.2, 0.0)]),
        bezier_curve('ParamHipL', [(0.0, 0.0), (1.1, -0.18), (2.7, -0.16), (4.2, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (1.1, 0.56), (2.7, 0.54), (4.2, 0.0)]),
        bezier_curve('ParamKneeL', [(0.0, 0.0), (1.1, 0.24), (2.7, 0.22), (4.2, 0.0)]),
        bezier_curve('ParamAnkleR', [(0.0, 0.0), (1.1, -0.36), (2.7, -0.34), (4.2, 0.0)]),
        bezier_curve('ParamAnkleL', [(0.0, 0.0), (1.1, 0.20), (2.7, 0.18), (4.2, 0.0)]),
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (1.1, 0.30), (2.7, 0.28), (4.2, 0.0)]),
        bezier_curve('ParamBodyAngleY', [(0.0, 0.0), (1.2, -3.2), (2.7, -3.0), (4.2, 0.0)]),
        bezier_curve('ParamAngleY', [(0.0, 0.0), (1.2, -7.5), (2.6, -6.5), (4.2, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (1.2, 5.5), (2.6, 5.0), (4.2, 0.0)]),
        bezier_curve('ParamMouthForm', [(0.0, 0.0), (1.0, 0.65), (3.0, 0.60), (4.2, 0.0)]),
        bezier_curve('ParamFoxEarPoseL', [(0.0, 0.0), (1.2, -0.18), (2.7, -0.15), (4.2, 0.0)]),
        bezier_curve('ParamFoxEarPoseR', [(0.0, 0.0), (1.2, -0.18), (2.7, -0.15), (4.2, 0.0)]),
    ]
    save('motions/web-curtsy.motion3.json', make_motion(4.2, curtsy_curves))

    # 3d. WeightShift (摇晃换重心): deliberate full-body left-right weight transfer with knee & hip coordination
    weight_curves = [
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (1.4, -0.62), (2.2, -0.58), (3.8, 0.62), (4.6, 0.58), (6.0, 0.0)]),
        bezier_curve('ParamBodyAngleX', [(0.0, 0.0), (1.4, -5.0), (2.2, -4.5), (3.8, 5.0), (4.6, 4.5), (6.0, 0.0)]),
        bezier_curve('ParamBodyAngleZ', [(0.0, 0.0), (1.4, -4.2), (2.2, -3.8), (3.8, 4.2), (4.6, 3.8), (6.0, 0.0)]),
        bezier_curve('ParamAngleX', [(0.0, 0.0), (1.5, -8.5), (2.3, -7.5), (3.9, 8.5), (4.7, 7.5), (6.0, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (1.5, 5.5), (2.3, 5.0), (3.9, -5.5), (4.7, -5.0), (6.0, 0.0)]),
        bezier_curve('ParamHipL', [(0.0, 0.0), (1.4, 0.45), (2.2, 0.42), (3.8, -0.22), (4.6, -0.20), (6.0, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (1.4, -0.22), (2.2, -0.20), (3.8, 0.45), (4.6, 0.42), (6.0, 0.0)]),
        bezier_curve('ParamKneeL', [(0.0, 0.0), (1.4, 0.12), (2.2, 0.10), (3.8, 0.48), (4.6, 0.45), (6.0, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (1.4, 0.48), (2.2, 0.45), (3.8, 0.12), (4.6, 0.10), (6.0, 0.0)]),
        bezier_curve('ParamAnkleL', [(0.0, 0.0), (1.4, 0.30), (2.2, 0.28), (3.8, -0.35), (4.6, -0.32), (6.0, 0.0)]),
        bezier_curve('ParamAnkleR', [(0.0, 0.0), (1.4, -0.35), (2.2, -0.32), (3.8, 0.30), (4.6, 0.28), (6.0, 0.0)]),
        bezier_curve('ParamWristLX', [(0.0, 0.0), (1.4, 0.20), (3.8, -0.18), (6.0, 0.0)]),
        bezier_curve('ParamWristRX', [(0.0, 0.0), (1.4, -0.18), (3.8, 0.20), (6.0, 0.0)]),
        bezier_curve('ParamWristLY', [(0.0, 0.0), (1.4, 0.12), (3.8, 0.04), (6.0, 0.0)]),
        bezier_curve('ParamWristRY', [(0.0, 0.0), (1.4, 0.04), (3.8, 0.12), (6.0, 0.0)]),
        bezier_curve('ParamTurnL', [(0.0, 0.0), (1.4, 0.28), (3.8, -0.22), (6.0, 0.0)]),
        bezier_curve('ParamTurnR', [(0.0, 0.0), (1.4, -0.22), (3.8, 0.28), (6.0, 0.0)]),
    ]
    save('motions/web-weight.motion3.json', make_motion(6.0, weight_curves))

    # 3e. LookAround (左右张望): showcases v22 smooth head-turn parallax, hair sway, alert fox ears & subtle stance shift
    look_curves = [
        bezier_curve('ParamAngleX', [(0.0, 0.0), (1.2, -17.5), (2.1, -16.5), (3.6, 17.5), (4.5, 16.5), (5.6, 0.0)]),
        bezier_curve('ParamAngleY', [(0.0, 0.0), (1.2, 2.5), (2.1, 1.5), (3.6, -2.0), (4.5, 2.0), (5.6, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (1.2, -5.0), (2.1, -4.5), (3.6, 5.5), (4.5, 5.0), (5.6, 0.0)]),
        bezier_curve('ParamEyeBallX', [(0.0, 0.0), (1.0, -0.55), (2.1, -0.50), (3.4, 0.55), (4.5, 0.50), (5.6, 0.0)]),
        bezier_curve('ParamBodyAngleX', [(0.0, 0.0), (1.3, -5.5), (2.2, -5.0), (3.7, 5.5), (4.6, 5.0), (5.6, 0.0)]),
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (1.3, -0.28), (3.7, 0.28), (5.6, 0.0)]),
        bezier_curve('ParamHipL', [(0.0, 0.0), (1.3, 0.20), (3.7, -0.15), (5.6, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (1.3, -0.15), (3.7, 0.20), (5.6, 0.0)]),
        bezier_curve('ParamKneeL', [(0.0, 0.0), (1.3, 0.22), (3.7, 0.08), (5.6, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (1.3, 0.08), (3.7, 0.22), (5.6, 0.0)]),
        bezier_curve('ParamFoxEarPoseL', [(0.0, 0.0), (1.0, 0.42), (2.1, 0.15), (3.5, -0.15), (4.4, 0.35), (5.6, 0.0)]),
        bezier_curve('ParamFoxEarPoseR', [(0.0, 0.0), (1.0, -0.15), (2.1, 0.20), (3.5, 0.42), (4.4, 0.20), (5.6, 0.0)]),
        blink_curve('ParamEyeLOpen', 5.6, 1.0, [2.7]),
        blink_curve('ParamEyeROpen', 5.6, 1.0, [2.7]),
    ]
    save('motions/web-look-around.motion3.json', make_motion(5.6, look_curves))

    # 3f. JointDance (全身舒展): multi-stage full-body showcase — arms, palm turns, chest cross, knees, hips, head
    dance_curves = [
        # Left arm: gather inward -> spread high -> palm turn -> relax
        bezier_curve('ParamWristLX', [(0.0, 0.0), (1.3, -0.58), (2.2, -0.52), (3.6, 0.58), (4.8, 0.42), (6.2, 0.20), (7.4, 0.0)]),
        bezier_curve('ParamWristLY', [(0.0, 0.0), (1.3, 0.18), (2.2, 0.24), (3.6, 0.56), (4.8, 0.80), (6.2, 0.32), (7.4, 0.0)]),
        bezier_curve('ParamWristLZ', [(0.0, 0.0), (1.3, -0.25), (3.6, 0.42), (4.8, -0.30), (6.2, 0.20), (7.4, 0.0)]),
        bezier_curve('ParamTurnL', [(0.0, 0.0), (1.3, -0.62), (2.2, -0.55), (3.6, 0.65), (4.8, 0.25), (6.2, -0.35), (7.4, 0.0)]),
        # Right arm: complementary motion
        bezier_curve('ParamWristRX', [(0.0, 0.0), (1.3, -0.46), (2.2, -0.42), (3.6, 0.58), (4.8, 0.42), (6.2, 0.20), (7.4, 0.0)]),
        bezier_curve('ParamWristRY', [(0.0, 0.0), (1.3, 0.22), (2.2, 0.26), (3.6, 0.64), (4.8, 0.48), (6.2, 0.26), (7.4, 0.0)]),
        bezier_curve('ParamWristRZ', [(0.0, 0.0), (1.3, 0.25), (3.6, -0.42), (4.8, 0.35), (6.2, -0.20), (7.4, 0.0)]),
        bezier_curve('ParamTurnR', [(0.0, 0.0), (1.3, 0.62), (2.2, 0.55), (3.6, -0.65), (4.8, -0.25), (6.2, 0.35), (7.4, 0.0)]),
        # Head & torso expressive arcs
        bezier_curve('ParamAngleX', [(0.0, 0.0), (1.4, -14.0), (3.5, 14.0), (5.2, -8.0), (7.4, 0.0)]),
        bezier_curve('ParamAngleY', [(0.0, 0.0), (1.4, -4.0), (3.5, 6.0), (5.2, 2.0), (7.4, 0.0)]),
        bezier_curve('ParamAngleZ', [(0.0, 0.0), (1.4, 7.5), (3.5, -7.5), (5.2, 5.0), (7.4, 0.0)]),
        bezier_curve('ParamBodyLean', [(0.0, 0.0), (1.4, -0.48), (3.5, 0.52), (5.4, -0.35), (7.4, 0.0)]),
        bezier_curve('ParamBodyAngleX', [(0.0, 0.0), (1.4, -5.0), (3.5, 5.5), (5.4, -3.5), (7.4, 0.0)]),
        bezier_curve('ParamBodyAngleZ', [(0.0, 0.0), (1.4, -3.5), (3.5, 4.0), (5.4, -2.5), (7.4, 0.0)]),
        # Legs: hip, knee, ankle step sequence
        bezier_curve('ParamHipL', [(0.0, 0.0), (1.4, 0.50), (3.5, -0.22), (5.4, 0.45), (7.4, 0.0)]),
        bezier_curve('ParamHipR', [(0.0, 0.0), (1.4, -0.22), (3.5, 0.52), (5.4, -0.20), (7.4, 0.0)]),
        bezier_curve('ParamKneeL', [(0.0, 0.0), (1.4, 0.65), (3.5, 0.12), (5.4, 0.52), (7.4, 0.0)]),
        bezier_curve('ParamKneeR', [(0.0, 0.0), (1.4, 0.14), (3.5, 0.62), (5.4, 0.16), (7.4, 0.0)]),
        bezier_curve('ParamAnkleL', [(0.0, 0.0), (1.4, -0.45), (3.5, 0.25), (5.4, -0.35), (7.4, 0.0)]),
        bezier_curve('ParamAnkleR', [(0.0, 0.0), (1.4, 0.25), (3.5, -0.45), (5.4, 0.22), (7.4, 0.0)]),
        bezier_curve('ParamMouthForm', [(0.0, 0.0), (1.2, 0.52), (4.8, 0.60), (7.4, 0.0)]),
        bezier_curve('ParamFoxEarPoseL', [(0.0, 0.0), (1.4, 0.35), (3.5, -0.20), (5.4, 0.32), (7.4, 0.0)]),
        bezier_curve('ParamFoxEarPoseR', [(0.0, 0.0), (1.4, -0.20), (3.5, 0.35), (5.4, 0.25), (7.4, 0.0)]),
    ]
    save('motions/web-joint-dance.motion3.json', make_motion(7.4, dance_curves))


def build_model_config():
    desktop = json.loads((SOURCE_DIR / 'Ling_Desktop.model3.json').read_text(encoding='utf-8'))

    def ref(name, file, fade_in=1.1, fade_out=1.1):
        return {
            'Name': name,
            'File': f'motions/{file}.motion3.json',
            'FadeInTime': fade_in,
            'FadeOutTime': fade_out,
        }

    motions = {
        **{
            group: [ref(f'{label} · {i + 1}', f'web-idle-{name}-{i}', 1.1, 1.1) for i in range(3)]
            for name, group, label in [
                ('soft', 'IdleSoft', '轻柔摇晃'),
                ('reading', 'IdleReading', '安静伴读'),
                ('focus', 'IdleFocus', '专注沉思'),
                ('rest', 'IdleRest', '慵懒小憩'),
                ('greet', 'IdleGreet', '轻快守候'),
                ('display', 'IdleDisplay', '全身展示'),
            ]
        },
        **{
            group: [ref(label, file, 0.45, 0.55)]
            for group, label, file in [
                ('TapHead', '点头微笑', 'web-nod'),
                ('TapEarLeft', '向左侧耳', 'web-listen-left'),
                ('TapEarRight', '向右侧耳', 'web-listen-right'),
                ('TapEyeRight', '左眼单眨', 'web-wink-left'),
                ('TapEyeLeft', '右眼单眨', 'web-wink-right'),
                ('Wave', '抬手招手', 'web-wave'),
                ('Stretch', '伸懒腰', 'web-stretch'),
                ('Curtsy', '轻步致意', 'web-curtsy'),
                ('WeightShift', '摇晃换重心', 'web-weight'),
                ('LookAround', '左右张望', 'web-look-around'),
                ('JointDance', '全身舒展', 'web-joint-dance'),
            ]
        },
    }

    hit_areas = [
        {'Id': area['Id'], 'Name': area['Name']}
        for area in desktop.get('HitAreas', [])
    ]

    config = {
        'Version': desktop['Version'],
        'FileReferences': {
            'Moc': desktop['FileReferences']['Moc'],
            'Textures': desktop['FileReferences']['Textures'],
            'Physics': desktop['FileReferences']['Physics'],
            'DisplayInfo': desktop['FileReferences']['DisplayInfo'],
            'Expressions': desktop['FileReferences']['Expressions'],
            'Motions': motions,
        },
        'Groups': desktop.get('Groups', []),
        'HitAreas': hit_areas,
    }
    save('ling.model3.json', config)

    originals = [
        'Ling.moc3',
        'Ling.physics3.json',
        'Ling.cdi3.json',
        *desktop['FileReferences']['Textures'],
    ]
    originals += sorted(
        str(p.relative_to(ROOT))
        for folder in ('expressions', 'motions')
        for p in (ROOT / folder).glob('*.json')
        if not p.name.startswith('web-')
    )
    save(
        'SOURCE.json',
        {
            'version': 24,
            'source': 'Ling_EX_v24/Ling_Desktop.model3.json',
            'originalSHA256': {
                p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                for p in originals
            },
            'webAdaptation': (
                '18 natural standing-sway idle clips (relaxed arms, no circling) '
                'and 11 full-body actions (head, torso, arms, palm turns, hips, knees, ankles); '
                'original model, 8 textures, expressions and physics retained.'
            ),
        },
    )


if __name__ == '__main__':
    if SOURCE_DIR.exists() and not (ROOT / 'Ling.moc3').exists():
        copy_originals()
    build_motions()
    build_model_config()
    print('v24: generated 18 natural swaying idle clips + 11 full-body actions and updated ling.model3.json.')
