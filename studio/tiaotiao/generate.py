"""Build the two independent sets of Tiaotiao cards. Never connects to a database."""
import argparse
import functools
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "tools")]
import check
import kit
import letters
import scene
import stories
import supplements
from details import DETAILS, LABELS
from extra import CUSTOM

SAN, MEMO = check.load_backend()
FONT = letters.load_font(letters.DEFAULT_FONT)
CREDIT = escape("Props adapted from Microsoft Fluent Emoji Flat. " +
                " ".join((HERE / 'Fluent-MIT.txt').read_text().split()))
MODEL = 'codex-studio-kit'
GROUPS = {'four': 1325, 'six_a': 1230, 'six_b': 1230, 'rest': 903, 'extra': 238}


def read(name):
    return json.loads((HERE / (name + '.json')).read_text(encoding='utf-8'))


WORDS, ASSETS, NAMES = map(read, ('words', 'props', 'labels'))
ADDITIONS = supplements.load(WORDS)
ASSETS.update(CUSTOM, **DETAILS)
for key, (description, drawing) in stories.compose(ASSETS).items():
    ASSETS[key] = drawing
    NAMES[key] = description
NAMES.update({k: k for k in CUSTOM.keys() | DETAILS.keys()})
NAMES.update(LABELS)


def prompts():
    output = {}
    for group in GROUPS:
        f = HERE / f'{group}.txt'
        if not f.exists():
            continue
        for line in f.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            key, code, sense, hook = [s.strip() for s in line.split('|')]
            if key in output or key not in WORDS or not (sense and hook):
                raise ValueError(f'Invalid or duplicate key: {key}')
            output[key] = (code, sense, hook)
    return output


def layout(word, chunks, size, x, base, gap, track, dots, brief=False):
    # Same Andika outlines as studio/tools/letters, without starting thousands of interpreters.
    return letters.layout(FONT, word, size=size, x=round(x,2), baseline=round(base,2),
                          anchor='middle', track=track, chunks=chunks, gap=gap,
                          split_dots=dots, prefix='wa', simplify=True)


def init_worker():
    letters.glyph_contours = functools.lru_cache(maxsize=256)(letters.glyph_contours)
    kit._word._run = layout


def lettering(card, entry):
    display = entry['display']
    card.word = card.title = display
    if ' ' in display and 'dance' not in entry:
        card.brief = {'dance': {'chunks': re.findall(r'\S+ *', display)}}
    length = len(display)
    word = card.write(gap=4 if length >= 11 else 9, track=1 if length >= 11 else 3, on='light')
    if word.size < 64:
        word = card.write(gap=0, track=0, on='light')
    if word.size < 64:
        raise ValueError(f'{display} needs custom lettering')


def describe(code, rabbit):
    _, _, keys, op = scene.parse(code)
    objects = [NAMES[k] for k in keys]
    if keys[0].startswith('@'):
        return rabbit + '，' + objects[0] + '。'
    if not all(objects):
        raise ValueError(f'No labels for {keys}')
    if op == ['*']:
        description = '三个' + objects[0] + '排成一组'
    elif op == ['?']:
        description = objects[0] + '旁有个问号'
    elif op == ['!']:
        description = objects[0] + '旁的' + objects[1] + '上画着禁止标记'
    elif op == ['~']:
        description = objects[0] + '右上方是' + objects[1]
    elif len(objects) > 1:
        description = objects[0]
        for relation, other in zip(op, objects[1:], strict=True):
            description += {'+': '和', '>': '用箭头指向', '/': '与', '=': '用等号连接'}[relation] + other
        if op[0] in ('+', '/'):
            description += '并排出现'
    else:
        description = '旁边是' + objects[0]
    return rabbit + '，' + description + '。'


def build(item):
    key, (code, sense, hook) = item
    try:
        entry = supplements.resolved(WORDS[key], ADDITIONS.get(key))
        card = kit.new(key, 'window', (32, 328, 768, 467), brief=entry, s=.86)
        actor = scene.paint(card, code, ASSETS)
        lettering(card, entry)
        raw = card.svg().replace('</title>', f'</title>\n<desc>{CREDIT}</desc>', 1)
        clean = SAN.clean(raw, allow_text=False, effects=True)
        errors, warnings = MEMO.check_structure(clean, card.word), []
        root = ET.fromstring(clean)
        identifiers = [el.attrib['id'] for el in root.iter() if 'id' in el.attrib]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError('Duplicate SVG ID')
        if set(re.findall(r"""url\(\s*['"]?#([^)'"\s]+)""",clean)) - set(identifiers):
            raise ValueError('Unresolved SVG reference')
        if check.census(ET.fromstring(raw)) != check.census(root):
            raise ValueError('SVG sanitizer would drop elements or attributes')
        check.check_word_art(root, MEMO, errors, warnings, card.word)
        if errors or not MEMO.strip_word_layer(clean) or len(raw.encode()) > 60000:
            raise ValueError(errors or 'Invalid word layer or size')
        alt = describe(code, actor)
        hook = hook if hook.endswith(('。','！','？','…')) else hook + '。'
        if len(hook)>34 or len(alt)>200:
            raise ValueError('Caption too long')
        meta = dict(display=entry['display'], first_example=entry['first_example'],
                    expected_old_sha256=None, sha256=hashlib.sha256(raw.encode()).hexdigest(),
                    license='generated', composition='contain', sense_zh=sense,
                    alt_zh=alt, hook_zh=hook, note_zh='', approved=False)
        return key,raw,meta,warnings
    except (Exception, SystemExit) as exc:
        return key,None,None,[str(exc)]


def generate(out, sample, jobs):
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    plans = prompts()
    if sample:
        plans = {k:plans[k] for k in sample}
    else:
        if len(WORDS)!=sum(GROUPS.values()) or plans.keys()!=WORDS.keys():
            raise ValueError(f'Expected {len(WORDS)} words, found {len(plans)}')
        plans = {k:plans[k] for k in WORDS}
    groups = {'tiaotiao': {}, 'tiaotiao-drafts': {}}
    errors = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp) / 'output'
        for name in groups:
            (target/name/'cards').mkdir(parents=True)
        with ProcessPoolExecutor(jobs, initializer=init_worker) as pool:
            for word,raw,entry,warnings in pool.map(build, plans.items(), chunksize=12):
                if warnings:
                    print('warning' if raw else 'error',word,*warnings,flush=True)
                if raw is None:
                    errors+=1
                    continue
                name = 'tiaotiao-drafts' if word in ADDITIONS else 'tiaotiao'
                path = target/name/'cards'/(word.replace(' ','_')+'.svg')
                with path.open('xb') as stream:
                    stream.write(raw.encode())
                groups[name][word]=entry
        if errors:
            raise ValueError(f'{errors} invalid cards')
        for name,entries in groups.items():
            # Words with no original example are for review only, never part of a release manifest.
            data = dict(release_id=name+'-v1', prompt_version='memo-1', model=MODEL, cards=entries)
            filename='manifest.json'
            if name.endswith('drafts'):
                data=dict(reason='proposed_content_pending_review', model=MODEL, cards=entries)
                filename='review.json'
            (target/name/filename).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            print(name,len(entries))
        target.rename(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--sample',nargs='+')
    p.add_argument('--jobs',type=int,default=4)
    args=p.parse_args()
    os.umask(0o077)
    generate(args.out,args.sample,args.jobs)
