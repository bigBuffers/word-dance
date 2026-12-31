"""Draw with canonical lemma keys but spell the complete display form on the card."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from basic import common as kit
from basic.common import add, rect, oval, path, group, close, start, cards, art

words = kit.words = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
# Preserve both the 64 px minimum size and a natural break between words.
WRAP = {'traditional chinese medicine': 'traditional', 'spring festival couplets': 'spring festival'}


def lettering(card, display):
    card.word = card.title = display
    if display in WRAP:
        first = WRAP[display]
        second = display.removeprefix(first + ' ')
        card.word = first
        upper = card.write(zone=(34, 317, 766, 394), on='light', track=1, size=72)
        card.word = second
        lower = card.write(zone=(34, 397, 766, 475), on='light', track=1, size=72)
        for letter in lower.letters:
            letter['i'] += len(first) + 1
            letter['id'] = f"wa-{letter['i']}-{letter['ch']}"
            letter['chunk'] = 1
        upper.letters.extend(lower.letters)
        upper.colors.append('indigo')
        upper.baseline = lower.baseline
        card.word, card.wordart = display, upper
    elif ' ' in display:
        # Assign colours by whole words, without inventing phonetic information.
        parts = display.split()
        chunks = [part + ' ' for part in parts[:-1]] + parts[-1:]
        card.brief = {'dance': {'chunks': chunks}}
        card.write(on='light', gap=3, track=1)
    else:
        card.write(on='light', gap=5 if len(display) > 11 else 12, track=2 if len(display) > 11 else 4)


def end(sense, alt, hook, note=''):
    card = kit._current
    key = card.word
    if not all(x.strip() for x in (sense, alt, hook)) or len(alt) > 200 or len(hook) > 34 or len(note) > 30:
        raise ValueError(f'{key} invalid captions: {hook}')
    # The original bilingual first examples are immutable release anchors.
    note = {
        'lay': '此处为及物动词，例句过去式应为 laid。',
        'consultation': '本句指预约看医生，也可译为“问诊”。',
        'emergency': '例句中的电话号码因地区而异。',
    }.get(key, note)
    entry = words[key]
    lettering(card, entry['display'])
    data = card.svg().encode()
    ElementTree.fromstring(data)
    if len(data) > 60000:
        raise ValueError(f'{key} exceeds 60 KB')
    art[key] = data
    cards[key] = dict(display=entry['display'], first_example=entry['first_example'],
                      expected_old_sha256=None, sha256=hashlib.sha256(data).hexdigest(),
                      license='generated', composition='contain', sense_zh=sense,
                      alt_zh=alt, hook_zh=hook, note_zh=note, approved=False)
    kit._current = None
