"""Build an offline gallery and 32 short practice sets for the new school illustrations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from school500.export import load_batch, render
from basic500.export import release, encode, fill, practice_page


def groups():
    cards = load_batch('finish-school')
    info = json.loads((HERE / 'words.json').read_text(encoding='utf-8'), object_pairs_hook=release.unique)
    release.require(cards.keys() == info.keys() and len(cards) == 765, '候选图与词表不一致')
    for word, entry in info.items():
        item = cards[word][1]
        release.require(all(item[k] == entry[k] for k in ('display', 'first_example')), word)
    for stage, label, count, decks in [(2, '初中', 328, 14), (3, '高中', 437, 18)]:
        words = [word for word, row in info.items() if row['stage'] == stage]
        release.require(len(words) == count, label)
        # Spread the remainder across the first few groups instead of a very short last group.
        size, extra = divmod(count, decks)
        offset = 0
        for i in range(decks):
            stop = offset + size + (i < extra)
            yield label, [cards[word] for word in words[offset:stop]]
            offset = stop


def package(dest):
    gallery, decks = [], []
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['组别', '学段', '词条', '本句词义', '画面', '联想提示', '英文例句', '中文例句', '提示'])
    archive_path = dest / '初高中图卡765.zip'
    with zipfile.ZipFile(archive_path, 'x', zipfile.ZIP_DEFLATED) as archive, ThreadPoolExecutor(4) as pool:
        for num, (label, tasks) in enumerate(groups(), 1):
            subset = [(w, e) for w, e, _, _ in tasks]
            key = release.sha(json.dumps(subset, sort_keys=True).encode())
            deck = dict(label=f'第 {num:02d} 组 · {label} · {len(tasks)} 词', cards=[])
            for task, (full, plain) in zip(tasks, pool.map(render, tasks), strict=True):
                word, entry, _, _ = task
                archive.writestr(f'带英文/{word}.svg', full)
                archive.writestr(f'无字/{word}.svg', plain)
                hint = ' '.join(filter(None, (entry['hook_zh'], entry['note_zh'])))
                row = dict(lemma=word, display=entry['display'], group=label, full=encode(full.encode()),
                           plain=encode(plain.encode()), sense=entry['sense_zh'], alt=entry['alt_zh'],
                           hint=hint, **entry['first_example'])
                gallery.append(row)
                exercise = {k: entry[k] for k in ('display', 'sense_zh', 'first_example', 'hook_zh', 'note_zh')}
                deck['cards'].append(dict(exercise, lemma=word, batch_sha256=key, plain=row['plain']))
                fields = [str(num), label, row['display'], row['sense'], row['alt'], entry['hook_zh'],
                          row['en'], row['zh'], entry['note_zh'] or '']
                writer.writerow(["'" + x if x.lstrip().startswith(('=', '@', '+', '-')) else x for x in fields])
            decks.append(deck)
        page = fill('gallery.html', '__GALLERY_JSON__', gallery)
        page = page.replace('word:x.lemma,', 'word:x.display,').replace('基础图卡', '初高中图卡')
        page = page.replace('</strong>', '</strong><a style="color:#12695c" href="看图想词.html">分组练习 ↗</a>', 1)
        # Keep the close control outside the illustration, even on a narrow screen.
        page = page.replace('<button id="close"', '<div class="bar"><span id="level"></span><button id="close"')
        page = page.replace('✕</button><img id="picture"', '✕</button></div><img id="picture"')
        page = page.replace('word:x.display,', 'level:x.group,word:x.display,')
        page = page.replace('</style>', """
.bar{display:flex;align-items:center;justify-content:space-between;padding:6px 12px 6px 20px;color:#116458}
#close{position:static;background:#eef6f3;min-width:43px;padding:6px}
#level{background:#e5f3ed;font-size:16px;font-weight:650;padding:4px 12px;border-radius:8px;white-space:nowrap}
#word{font-size:clamp(23px,6vw,30px)}
</style>""")
        release.require('id="level"' in page and 'level:x.group' in page and '</div><img id="picture"' in page,
                        '请检查图卡模板')
        files = {'图卡总览.html': page.encode(), '看图想词.html': practice_page(decks).encode(),
                 '单词清单.csv': table.getvalue().encode('utf-8-sig')}
        for name, content in files.items():
            archive.writestr(name, content)
            (dest / name).write_bytes(content)
    with zipfile.ZipFile(archive_path) as check:
        release.require(len(check.namelist()) == len(set(check.namelist())) == 1533 and check.testzip() is None,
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
    print('765 entries, 1530 SVGs, 32 decks, verified archive', args.out)
