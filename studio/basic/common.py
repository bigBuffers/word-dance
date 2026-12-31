"""Shared drawing primitives. Each call to start/end emits one unapproved memo-1 drawing."""
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import kit

words = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
cards = {}
art = {}
_current = None


def start(word, top, bottom):
    global _current
    if _current is not None or word in cards:
        raise ValueError(f'Unexpected start of {word}')
    _current = kit.new(word, 'window', (44, 326, 756, 476), brief=words[word], s=.86)
    fill = _current.lin('basicBg', 0, top, 1, bottom)
    _current.add(f'<rect width="800" height="500" fill="{fill}"/>', 'back')
    return _current


def end(sense, alt, hook):
    global _current
    word = _current.word
    if not all([sense.strip(), alt.strip(), hook.strip()]) or len(alt) > 200 or len(hook) > 34:
        raise ValueError(f'{word} invalid captions: {hook}')
    # The contrast decision depends on the lower third, not the sky in the scene.
    _current.write(on='dark' if word in {'planet', 'satellite', 'temperature'} else 'light')
    raw = _current.svg().encode()
    ElementTree.fromstring(raw)
    if len(raw) > 60000:
        raise ValueError(f'{word} exceeds 60 KB')
    art[word] = raw
    cards[word] = dict(display=words[word]['display'], first_example=words[word]['first_example'],
                       expected_old_sha256=None, sha256=hashlib.sha256(raw).hexdigest(),
                       license='generated', composition='contain', sense_zh=sense,
                       alt_zh=alt, hook_zh=hook, note_zh='', approved=False)
    _current = None


def add(raw_svg):
    _current.add(raw_svg)


def group(transform):
    add(f'<g transform="{transform}">')


def close():
    add('</g>')


def rect(x, y, w, h, r, col):
    add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"/>')


def oval(cx, cy, rx, ry, col, opacity=1):
    add(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{col}" opacity="{opacity}"/>')


def path(d, col, width=0):
    pen = (f'fill="none" stroke="{col}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"'
           if width else f'fill="{col}"')
    add(f'<path d="{d}" {pen}/>')
