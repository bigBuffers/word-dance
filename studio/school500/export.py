"""Export the 120 previously unillustrated words and 500 school cards for offline practice."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
BATCHES = HERE.parent / 'batches'
LABELS = dict(world='万物与科学', people='人物与生活', actions='动作与行为', qualities='性质与感受')
sys.path.insert(0, str(HERE.parent))
from basic500.export import release, encode, fill, practice_page


def load_batch(name):
    path = BATCHES / name
    data, _ = release.load(argparse.Namespace(manifest=path / 'manifest.json', action='preview',
                                               confirm_sha256=None))
    return {word: (word, entry, path / 'cards', data['model']) for word, entry in data['cards'].items()
            if entry['expected_old_sha256'] is None}


def groups():
    school = load_batch('school-500')
    info = json.loads((HERE / 'words.json').read_text(encoding='utf-8'), object_pairs_hook=release.unique)
    release.require(school.keys() == info.keys() and len(school) == 500, '词表与学校配图不一致')
    for word, row in info.items():
        entry = school[word][1]
        release.require(entry['first_example'] == row['first_example'] and entry['display'] == row['display'], word)
    for category, label in LABELS.items():
        selected = [school[w] for w, row in info.items() if row['category'] == category]
        release.require(len(selected) == 125, label)
        yield label, selected, 25

    earlier = {}
    for name in ('basic-10', 'basic-100', 'association-01'):
        batch = load_batch(name)
        release.require(not (batch.keys() & (earlier.keys() | school.keys())), '词头重复')
        earlier.update(batch)
    release.require(len(earlier) == 120, '基础图卡数量有误')
    yield '基础配图', list(earlier.values()), 20


def render(task):
    word, entry, directory, model = task
    card = release.prepare(directory, word, entry, model)
    plain = release.memo.strip_word_layer(card.svg)
    release.require(plain and 'word-art' not in plain and 'word-art' in card.svg, f'{word} 词层校验失败')
    plain = re.sub(r'<title>.*?</title>', '<title>无字图卡</title>', plain, flags=re.S)
    return card.svg, plain


def package(dest):
    gallery, decks = [], []
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['组别', '分类', '单词', '本句词义', '画面', '联想提示', '英文例句', '中文例句'])
    with zipfile.ZipFile(dest / '单词图卡620.zip', 'x', zipfile.ZIP_DEFLATED) as archive, ThreadPoolExecutor(4) as pool:
        for label, tasks, size in groups():
            for i, (task, (full, plain)) in enumerate(zip(tasks, pool.map(render, tasks), strict=True)):
                word, entry, _, _ = task
                if i % size == 0:
                    num = len(decks) + 1
                    decks.append(dict(label=f'第 {num:02d} 组 · {label} · {size} 词', cards=[]))
                    # A change to a card or example invalidates only its own practice history.
                    subset = [(w, e) for w, e, _, _ in tasks[i:i + size]]
                    key = release.sha(json.dumps(subset, sort_keys=True).encode())
                archive.writestr(f'带英文/{word}.svg', full)
                archive.writestr(f'无字/{word}.svg', plain)
                row = dict(lemma=word, group=label, full=encode(full.encode()), plain=encode(plain.encode()),
                           sense=entry['sense_zh'], alt=entry['alt_zh'], hint=entry['hook_zh'], **entry['first_example'])
                gallery.append(row)
                exercise = {k: entry[k] for k in ('display', 'sense_zh', 'first_example', 'hook_zh', 'note_zh')}
                decks[-1]['cards'].append(dict(exercise, lemma=word, batch_sha256=key, plain=row['plain']))
                fields = [str(num), label, word, row['sense'], row['alt'], row['hint'], row['en'], row['zh']]
                writer.writerow(["'" + x if x.lstrip().startswith(('=', '@', '+', '-')) else x for x in fields])
        release.require([len(d['cards']) for d in decks] == [25] * 20 + [20] * 6, '练习组大小不符')
        page = fill('gallery.html', '__GALLERY_JSON__', gallery)
        page = page.replace('</strong>', '</strong><a style="color:#12695c" href="看图想词.html">分组练习 ↗</a>', 1)
        files = {'图卡总览.html': page.encode(), '看图想词.html': practice_page(decks).encode(),
                 '单词清单.csv': table.getvalue().encode('utf-8-sig')}
        for name, content in files.items():
            archive.writestr(name, content)
            (dest / name).write_bytes(content)
    with zipfile.ZipFile(dest / '单词图卡620.zip') as check:
        release.require(len(check.namelist()) == len(set(check.namelist())) == 1243 and check.testzip() is None,
                        '压缩包校验失败')


if __name__ == '__main__':
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path, help='New output directory')
    args = cli.parse_args()
    if args.out.exists() or args.out.is_symlink():
        cli.error('输出目录必须是新目录')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp) / 'bundle'
        dest.mkdir()
        package(dest)
        dest.rename(args.out)
    print('620 words, 1240 SVGs, 26 decks, verified archive', args.out)
