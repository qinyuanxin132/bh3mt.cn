"""Copy unmodified v24 desktop resources and build gentle web motions for Ling v24."""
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


def curve(pid, duration, center, amplitude=0, period=None, phase=0):
    period = period or duration
    points = [
        (i / 2, round(center + amplitude * math.sin(2 * math.pi * (i / 2) / period + phase), 7))
        for i in range(int(duration * 2) + 1)
    ]
    segments = list(points[0])
    for t, v in points[1:]:
        segments += [0, t, v]
    return {'Target': 'Parameter', 'Id': pid, 'Segments': segments}


def finish(d):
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
    d['FadeInTime'] = 1.2
    d['FadeOutTime'] = 1.2
    return d


def build_motions():
    # Each preset has three visibly different, moderate full-body poses,
    # now using v24's native hip/knee/ankle and forearm-turn parameters.
    profiles = {
        'soft': dict(lean=0.42, hand=0.20, y=0.0, z=1.0, hip=0.11, knee=0.07, turn=0.14),
        'reading': dict(lean=0.20, hand=0.32, y=-2.2, z=0.5, hip=0.06, knee=0.05, turn=0.18),
        'focus': dict(lean=0.24, hand=0.18, y=-1.1, z=0.4, hip=0.07, knee=0.05, turn=0.12),
        'rest': dict(lean=0.30, hand=0.08, y=-1.5, z=1.4, lid=0.78, hip=0.08, knee=0.06, turn=0.10),
        'greet': dict(lean=0.34, hand=0.56, y=0.5, z=1.1, hip=0.12, knee=0.08, turn=0.22),
        'display': dict(lean=0.55, hand=0.38, y=0.0, z=1.3, hip=0.15, knee=0.10, turn=0.24),
    }

    for name, p in profiles.items():
        for variant in range(3):
            d = load('motions/idle_desktop.motion3.json')
            duration = 24
            d['Meta']['Duration'] = duration
            d['Curves'] = []
            side = 1 if variant != 1 else -1
            period = 12 + variant * 3
            for pid, center, amp, cycle, phase in [
                ('ParamBreath', 0.34, 0.13, 6, 0),
                ('ParamAngleX', side * 0.8, 1.0, period, 0),
                ('ParamAngleY', p['y'], 0.35, period, 0),
                ('ParamAngleZ', side * p['z'] * 0.5, p['z'] * 0.5, period, 0),
                ('ParamBodyAngleX', side * 0.5, 1.0, period, 0),
                ('ParamBodyAngleY', 0, 0.55, period, 0),
                ('ParamBodyAngleZ', 0, 0.8, period, 0),
                ('ParamBodyLean', 0, p['lean'], period, 0),
                ('ParamEyeBallY', -0.15 if name == 'reading' else 0, 0.025, period, 0),
                ('ParamWristLX', 0, 0.13, period, 0),
                ('ParamWristRX', 0, 0.13, period, 3.14),
                ('ParamWristLY', p['hand'] if variant != 1 else 0.06, 0.07, period, 0),
                ('ParamWristRY', p['hand'] if variant != 0 else 0.06, 0.07, period, 3.14),
                ('ParamWristLZ', 0, 0.16, 6 + variant, 0),
                ('ParamWristRZ', 0, 0.16, 6 + variant, 3.14),
                ('ParamTurnL', 0, p['turn'], period, 0.4),
                ('ParamTurnR', 0, p['turn'], period, 3.54),
                ('ParamHipL', side * 0.03, p['hip'], period, 0),
                ('ParamHipR', -side * 0.03, p['hip'], period, 3.14),
                ('ParamKneeL', 0.04, p['knee'], period, 0.3),
                ('ParamKneeR', 0.04, p['knee'], period, 3.44),
                ('ParamAnkleL', 0, p['hip'] * 0.7, period, 0.2),
                ('ParamAnkleR', 0, p['hip'] * 0.7, period, 3.34),
                ('ParamFoxEarPoseL', 0, 0.23, period, 0),
                ('ParamFoxEarPoseR', 0, 0.23, period, 1),
            ]:
                d['Curves'].append(curve(pid, duration, center, amp, cycle, phase))
            for pid in ('ParamEyeLOpen', 'ParamEyeROpen'):
                lid = p.get('lid', 1)
                seg = [0, lid]
                for t in (3 + variant, 9 + variant, 17 + variant):
                    seg += [0, t, lid, 0, t + 0.16, 0.04, 0, t + 0.30, 0.04, 0, t + 0.5, lid]
                seg += [0, duration, lid]
                d['Curves'].append({'Target': 'Parameter', 'Id': pid, 'Segments': seg})
            save(f'motions/web-idle-{name}-{variant}.motion3.json', finish(d))

    for src, name in [
        ('nod_smile', 'nod'),
        ('listen_left', 'listen-left'),
        ('listen_right', 'listen-right'),
        ('wink_L', 'wink-left'),
        ('wink_R', 'wink-right'),
        ('flick_L', 'flick-left'),
        ('flick_R', 'flick-right'),
    ]:
        d = load(f'motions/{src}.motion3.json')
        for c in d['Curves']:
            if c['Id'].startswith('ParamAngle'):
                scale_values(c, lambda v: v * 0.45)
            elif c['Id'].startswith('ParamFoxEarPose'):
                scale_values(c, lambda v: v * 0.28)
            elif c['Id'].startswith('ParamBrow'):
                scale_values(c, lambda v: v * 0.65)
            elif c['Id'] == 'ParamMouthForm':
                scale_values(c, lambda v: v * 0.65)
        save(f'motions/web-{name}.motion3.json', finish(d))

    d = load('motions/web-idle-soft-0.motion3.json')
    d['Meta']['Duration'] = 6
    d['Curves'] = [
        curve('ParamBreath', 6, 0.30, 0.12, 6),
        curve('ParamAngleY', 6, 0, 0.3, 6),
    ]
    for pid in ('ParamEyeLOpen', 'ParamEyeROpen'):
        d['Curves'].append({
            'Target': 'Parameter',
            'Id': pid,
            'Segments': [0, 1, 0, 2.8, 1, 0, 2.95, 0.04, 0, 3.08, 0.04, 0, 3.28, 1, 0, 6, 1],
        })
    save('motions/web-breathe.motion3.json', finish(d))

    # Brief gestures return arm, forearm-turn, and lower-body channels to neutral.
    for name, left, right, lean, turn, hip, knee in [
        ('wave', 0.60, 0.08, 0.22, 0.24, 0.08, 0.06),
        ('stretch', 0.43, 0.43, 0.25, 0.20, 0.10, 0.08),
        ('weight', 0.15, 0.15, 0.58, 0.14, 0.18, 0.16),
    ]:
        d = load('motions/web-breathe.motion3.json')
        d['Meta']['Duration'] = 6
        for pid, peak in [
            ('ParamWristLY', left),
            ('ParamWristRY', right),
            ('ParamWristLX', -0.16),
            ('ParamWristRX', 0.16),
            ('ParamWristLZ', 0.22),
            ('ParamWristRZ', -0.22),
            ('ParamTurnL', turn),
            ('ParamTurnR', -turn * 0.7),
            ('ParamHipL', hip),
            ('ParamHipR', -hip),
            ('ParamKneeL', knee),
            ('ParamKneeR', knee * 0.5),
            ('ParamAnkleL', hip * 0.6),
            ('ParamAnkleR', -hip * 0.6),
            ('ParamBodyLean', lean),
            ('ParamBodyAngleZ', 1.0),
        ]:
            c = curve(pid, 6, 0)
            c['Segments'] = [0, 0, 0, 1.8, peak, 0, 3, peak * 0.7, 0, 4.2, peak, 0, 6, 0]
            d['Curves'].append(c)
        save(f'motions/web-{name}.motion3.json', finish(d))


def build_model_config():
    desktop = json.loads((SOURCE_DIR / 'Ling_Desktop.model3.json').read_text(encoding='utf-8'))

    def ref(name, file):
        return {
            'Name': name,
            'File': f'motions/{file}.motion3.json',
            'FadeInTime': 1.2,
            'FadeOutTime': 1.2,
        }

    motions = {
        **{
            group: [ref(f'{label} · {i + 1}', f'web-idle-{name}-{i}') for i in range(3)]
            for name, group, label in [
                ('soft', 'IdleSoft', '轻柔陪伴'),
                ('reading', 'IdleReading', '安静阅读'),
                ('focus', 'IdleFocus', '专注写码'),
                ('rest', 'IdleRest', '放松小憩'),
                ('greet', 'IdleGreet', '轻轻招呼'),
                ('display', 'IdleDisplay', '橱窗展示'),
            ]
        },
        **{
            group: [ref(label, file)]
            for group, label, file in [
                ('TapHead', '轻轻点头', 'web-nod'),
                ('TapEarLeft', '向左侧耳', 'web-listen-left'),
                ('TapEarRight', '向右侧耳', 'web-listen-right'),
                ('TapEyeRight', '左眼单眨', 'web-wink-left'),
                ('TapEyeLeft', '右眼单眨', 'web-wink-right'),
                ('FlickLeft', '左耳轻动', 'web-flick-left'),
                ('FlickRight', '右耳轻动', 'web-flick-right'),
                ('Breathe', '舒缓呼吸', 'web-breathe'),
                ('Wave', '抬手招呼', 'web-wave'),
                ('Stretch', '双臂舒展', 'web-stretch'),
                ('WeightShift', '左右换重心', 'web-weight'),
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
                '18 varied full-body idle clips (with native v24 hip/knee/ankle and forearm-turn channels) '
                'and 11 bounded actions; original model, 8 textures, expressions and physics retained.'
            ),
        },
    )


if __name__ == '__main__':
    if SOURCE_DIR.exists():
        copy_originals()
    build_motions()
    build_model_config()
    print('v24: copied originals, generated 18 varied idle clips, 11 moderate actions, and recorded hashes.')
