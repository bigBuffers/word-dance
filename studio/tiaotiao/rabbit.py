"""Tiaotiao for the SVG memory-card studio, based on the app's brand/Rabbit.tsx.

The face, scarf, feet and ears use the original nose-centred coordinates. A pose
fits in a 220 × 250 box centred at (x, y). Standing feet touch y + 120 * scale.
Give each rabbit in a single SVG a different short uid for its two gradients.
"""
from math import isfinite
import re


POSES = (
    'wave', 'cheer', 'jump', 'point', 'think', 'read', 'sad', 'surprise', 'worry',
    'love', 'push', 'run', 'cold', 'work', 'listen', 'look', 'angry', 'sleep',
    'inspect', 'trophy',
)
INK = '#412535'
BLUSH = '#ffac99'
GOLD = '#ffb32e'
BLUE = '#2560a3'


def _group(transform, *parts):
    return f'<g transform="{transform}">' + ''.join(parts) + '</g>'


def _path(d, fill):
    return f'<path d="{d}" fill="{fill}"/>'


def _line(d, width, color=INK):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"/>'


def _oval(x, y, rx, ry, fill, angle=0):
    tr = f' transform="rotate({angle} {x} {y})"' if angle else ''
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}"{tr}/>'


def _shine(x, y, n=1):
    return _group(f'translate({x} {y}) scale({n})',
                  _path('M0-11Q1-1 9 0Q1 1 0 11Q-1 1-9 0Q-1-1 0-11', GOLD))


def _face(pose, fur):
    away = pose in ('sad', 'worry')
    closed = pose in ('sleep', 'cheer', 'love', 'trophy')
    x, y = {
        'think': (4, -4), 'read': (1, 3), 'inspect': (4, 1), 'push': (5, 0),
        'point': (5, -2), 'look': (5, -1), 'sad': (1, 2), 'angry': (4, 0),
        'run': (4, -1), 'listen': (4, -2), 'jump': (3, -2),
    }.get(pose, (2, -1))
    tilt = {
        'think': -12, 'look': -7, 'listen': -9, 'worry': 7, 'sad': 8, 'sleep': 15,
        'read': 4, 'push': 8, 'jump': -5, 'run': 7, 'inspect': 5, 'surprise': -4,
    }.get(pose, 0)
    angles = {
        'cold': (-9, 9), 'sad': (-61, 61), 'sleep': (-62, 63), 'jump': (-39, -6),
        'run': (-55, -33), 'cheer': (-38, -6), 'listen': (-13, 40), 'work': (-26, 24),
        'think': (-37, 21), 'look': (-26, 17), 'push': (-48, -20), 'worry': (-39, 34),
        'surprise': (-9, 9), 'angry': (-31, 30),
    }.get(pose, (-16, 16))
    head = []
    ear_length = {'sleep': .81, 'sad': .86, 'think': .96}.get(pose, 1)
    for side, angle in zip((-1, 1), angles):
        head.append(_group(f'translate({side * 16} -15) rotate({angle}) scale(1 {ear_length})',
                           _oval(0, -24, 12, 35, fur),
                           _oval(0, -25, 6.5, 25, BLUSH),
                           _oval(0, -28, 4.5, 18, '#ff948e')))
    head.append(_path('M-36 0Q-33-30 0-30Q33-30 36 0C43 36-43 36-36 0', fur))
    for cx in (-23, 23):
        head.append(_oval(cx + x * .5, 9, 7.5, 4.1, '#ffab94'))
    if pose == 'cold':
        head.append(_line('M-20-4l8 4-8 3M20-4l-8 4 8 3M-5 12l3-3 4 3 3-3', 2.8))
    elif closed:
        head.append(_line('M-22 0q6 6 12 0M10 0q6 6 12 0' if pose == 'sleep' else
                          'M-22 2Q-16-10-10 2M10 2Q16-10 22 2', 3.6))
    else:
        for cx in (x - 16, x + 16):
            bigger = pose == 'surprise' or (pose == 'inspect' and cx > 0)
            head += [_oval(cx, y, 5.6 if bigger else 4.7, 7.3 if bigger else 6.4, INK),
                     _oval(cx - 1.1, y - 2.6, 1.8, 1.8, 'white')]
        if away:
            head.append(_line('M-23-9Q-16-8-11-14M25-9Q19-8 14-14', 2.6))
        if pose in ('angry', 'push'):
            head.append(_line('M-20-13L-6-7M13-7L26-13', 3.2))
    head.append(_path(f'M{x-3} 4q3-2 6 0q-3 6-6 0', '#8d4650'))
    if pose in ('sad', 'worry', 'angry'):
        head.append(_line(f'M{x-5} 14q5-6 10 0', 2.4))
    elif pose in ('listen', 'surprise', 'sleep', 'look'):
        head.append(_oval(x, 12, 3.7 if pose == 'surprise' else 2.6, 4, '#572838'))
    elif pose == 'think':
        head.append(_line('M2 13Q6 14 10 11', 2.4))
    elif pose in ('inspect', 'read', 'push', 'work', 'love'):
        head.append(_line(f'M{x-5} 10q5 6 10 0', 2.4))
    elif pose != 'cold':
        head += [_path(f'M{x-6} 8q6 2 12 0q0 9-6 9q-6 0-6-9', '#572838'),
                 _path(f'M{x-4} 14q4-4 8 0q-4 5-8 0', '#ff8173')]
    if pose == 'sad':
        head.append(_path('M-15 8Q-24 19-16 20Q-9 20-15 8', '#51b7ed'))
    if pose == 'worry':
        head.append(_path('M-32-23Q-44-6-32-6Q-22-6-32-23', '#4faee5'))
    if pose == 'work':
        head += [_path('M-34-12Q-32-37-5-37H5Q32-37 34-12Z', GOLD),
                 _line('M-36-12H37', 7, '#ed8226'), _line('M0-37V-18', 10, '#ffdb54'),
                 _line('M-23-22L-18-27', 4, '#fff4a7')]
    return _group(f'rotate({tilt})', *head)


def _feet(pose, fur):
    if pose in ('cheer', 'jump', 'run'):
        lift = 7 if pose == 'run' else 0
        return ''.join(_group(f'translate({s * 27} {60 + s * lift}) rotate({-32 * s})',
                              _oval(0, 0, 15, 9, fur), _oval(0, 0, 7, 5, BLUSH))
                       for s in (-1, 1))
    if pose == 'push':
        return _oval(-25, 69, 15, 9, fur, -28) + _oval(19, 71, 15, 9, fur, -9)
    return _oval(-16, 71, 15, 9, fur, 10) + _oval(16, 71, 15, 9, fur, -10)


def _arms(pose, fur):
    left = _oval(-24, 47, 10, 16, fur, -22)
    right = _oval(24, 47, 10, 16, fur, 22)
    if pose in ('wave', 'cheer', 'jump'):
        angle = 56 if pose == 'jump' else 40
        def raise_paw(side):
            return _group(f'translate({27 * side} 37) rotate({side * angle})',
                          _oval(0, -11, 10, 18, fur), _oval(0, -19, 5, 4.2, BLUSH))
        if pose == 'wave':
            return left + raise_paw(1) + _line('M48 1q6 2 9 8M52-6q8 3 11 10', 2.5, BLUE)
        return raise_paw(1) + raise_paw(-1)
    if pose == 'point':
        return (left + _oval(37, 31, 23, 9, fur, -22) + _oval(56, 22, 10, 5, fur, -16)
                + _line('M51 4l3 7M65 1l-3 8', 3, GOLD))
    if pose == 'push':
        return (_oval(39, 33, 23, 9, fur, -11) + _oval(56, 26, 7, 13, fur)
                + _oval(21, 49, 35, 10, fur, -6) + _oval(53, 44, 8, 13, fur))
    if pose == 'run':
        return (_oval(-29, 42, 19, 9, fur, -22) + _oval(29, 39, 19, 10, fur, -43)
                + _line('M-63 55h16M-56 67h9', 3, BLUE))
    if pose == 'listen':
        return (left + _oval(32, 24, 10, 21, fur, 16) + _oval(40, 8, 9, 13, fur, 12)
                + _oval(37, 7, 4, 7, BLUSH) + _line('M52-8Q46 0 53 8M61-15Q48 0 62 16', 3.5, BLUE))
    if pose == 'surprise':
        return (_oval(-28, 26, 10, 19, fur, -6) + _oval(28, 26, 10, 19, fur, 6)
                + _line('M39-23l10-13M44-14l15-6M-40-21l-8-11', 4, GOLD))
    if pose == 'think':
        return (_oval(-8, 50, 21, 9, fur, 7) + _oval(15, 34, 10, 20, fur, 27)
                + _oval(6, 21, 10, 8, fur))
    if pose in ('sad', 'cold', 'worry', 'angry', 'sleep'):
        if pose == 'angry':
            return _oval(7, 45, 23, 9, fur, 11) + _oval(-7, 47, 23, 9, fur, -8)
        arms = _oval(-15, 43, 10, 18, fur, 49) + _oval(15, 43, 10, 18, fur, -49)
        if pose == 'cold':
            arms += _line('M42 24l5 8-5 7 5 8M-44-4l-4 8 4 7-5 7', 3, BLUE)
        if pose == 'sleep':
            arms += _path('M42-49C11-43 35-5 53-30Q33-26 42-49', GOLD) + _shine(54, -48, .6)
        return arms
    if pose == 'read':
        return (_path('M-35 30Q-13 28 1 38Q14 28 37 30V62Q16 61 1 70Q-14 61-35 62Z', BLUE)
                + _path('M1 38Q14 28 37 30V62Q16 61 1 70Z', '#369fcb')
                + _line('M-32 29Q-14 27 1 36Q15 27 34 29', 3, '#fff7da')
                + _line('M-23 41L-11 43', 3, '#ffcf52')
                + _oval(-33, 50, 7, 10, fur) + _oval(35, 50, 7, 10, fur))
    if pose == 'love':
        return (_path('M0 68C-54 39-14 18 0 37C14 18 54 39 0 68', '#eb3556')
                + _line('M-18 38q2-4 7-3', 3, '#ffb1a7')
                + _oval(-24, 51, 9, 14, fur, -45) + _oval(24, 51, 9, 14, fur, 45))
    if pose == 'inspect':
        return (left + _line('M27 17L43 47', 7, BLUE)
                + '<ellipse cx="20" cy="1" rx="17" ry="17" fill="#c7ffff" opacity=".3"/>'
                + _line('M37 1a17 17 0 1 1-34 0a17 17 0 1 1 34 0', 4, BLUE)
                + _line('M10-6Q12-10 16-10', 2.6, '#fff') + _oval(31, 42, 17, 10, fur, -16))
    if pose == 'work':
        return (left + _group('rotate(19 42 37)',
                             _line('M42 20V58', 9, '#3e516f'),
                             _path('M37 26Q22 17 36 4V16H48V4Q62 17 47 26Z', '#3e516f'),
                             _line('M42 29V57', 3, '#85a6bc'))
                + _oval(30, 42, 17, 10, fur, -5))
    if pose == 'trophy':
        return (left + _line('M47 17V43M37 43H57', 7, '#d27c15')
                + _line('M35 0H29Q28 16 44 17M57 0H64Q65 16 50 17', 3, GOLD)
                + _path('M34-3H60Q60 21 47 22Q34 21 34-3', GOLD)
                + _line('M40 1Q40 8 43 12', 3, '#fff8ba') + _shine(49, -19, .8)
                + _oval(35, 33, 19, 10, fur, -22))
    return left + right


def rabbit(pose='wave', x=0, y=0, scale=1.0, flip=False, uid='r'):
    """Return an embeddable SVG group. By default Tiaotiao gestures to the right."""
    if pose not in POSES:
        raise ValueError(f'Unknown Tiaotiao pose: {pose}')
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', uid):
        raise ValueError('Use a short SVG name for uid')
    if not all(map(isfinite, (x, y, scale))) or scale <= 0:
        raise ValueError('Invalid Tiaotiao position or scale')
    fur = f'url(#{uid}f)'
    scarf = f'url(#{uid}s)'
    sx = (-1 if flip else 1) * scale * 1.58
    sy = scale * 1.58
    return (
        f'<g transform="translate({x:g} {y:g}) scale({sx:g} {sy:g}) translate(0 -4)"'
        ' stroke-linecap="round" stroke-linejoin="round">'
        f'<defs><linearGradient id="{uid}s" x2="0" y2="1">'
        '<stop stop-color="#ff9b4e"/><stop offset="1" stop-color="#e9362f"/></linearGradient>'
        f'<radialGradient id="{uid}f" cx=".43" cy=".32" r=".74">'
        '<stop stop-color="#fff"/><stop offset=".6" stop-color="#fffaf0"/>'
        '<stop offset="1" stop-color="#f4c9b0"/></radialGradient></defs>'
        + _oval(-24, 53, 11, 11, '#fff7e5')
        + _path('M-19 17Q-37 50-22 67Q0 80 22 67Q37 50 19 17Z', fur)
        + _oval(0, 50, 16, 20, '#fffefa')
        + _feet(pose, fur)
        + _path('M-12 22C-36 5-40 41-63 23L-59 35L-67 42Q-51 53-40 40L-16 33Z', '#e4482e')
        + _path('M-16 21Q-32 17-47 35Q-56 40-62 32L-63 23C-42 39-41 4-12 22Z', '#ff9055')
        + _line('M-54 30l-3 15M-47 31l-2 13', 2.7, '#ffbd62')
        + _face(pose, fur)
        + _path('M-26 18Q0 29 26 18Q35 22 27 33Q5 45-27 33Q-34 23-26 18', scarf)
        + _line('M-24 21Q0 31 25 21', 3, '#ffb061')
        + _path('M12 25Q10 33 16 37L22 34Q17 30 18 23', '#ffd073')
        + _line('M-8 27.5L-5 35 0 29 5 35 8 27.5', 2.7, '#fff8e5')
        + _arms(pose, fur) + '</g>'
    )
