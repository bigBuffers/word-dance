"""Build a portable practice set from the unapproved basic-500 batch. No database access."""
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
sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
import image_release as release
from image_review import encode, fill

LABELS = dict(living='自然与生命', objects='日常物品与科技', places='城市与出行', ideas='概念与生活')
SIZE = 25


def practice_page(decks):
    """Reuse the studio quiz, keeping progress under a separate key for each set."""
    page = fill('recall.html', '__CARDS_JSON__', decks)
    marker = "const cards=JSON.parse(get('deck').textContent);"
    picker = """
const sets=JSON.parse(get('deck').textContent);
const picker=document.createElement('select');
picker.id='part';picker.setAttribute('aria-label','选择练习组');
picker.style.cssText='margin:0 0 12px;width:100%;max-width:100%;font:inherit;padding:10px;border-radius:10px;color:#12473f;background:white;border:1px solid #b5cec7';
for(const {label} of sets)picker.add(new Option(label));
const index=Number(new URL(location.href).searchParams.get('part'))-1;
picker.selectedIndex=Number.isInteger(index)&&sets[index]?index:0;
picker.onchange=()=>{const url=new URL(location.href);url.searchParams.set('part',picker.selectedIndex+1);location.assign(url.href)};
document.querySelector('header').after(picker);
const cards=sets[picker.selectedIndex].cards;
"""
    release.require(page.count(marker) == 1, '复习模板已更改')
    page = page.replace("review.href='配图复核.html'", "review.href='图卡总览.html'")
    page = page.replace('查看原图、新图和例句', '查看全部图卡和例句')
    return page.replace(marker, picker)


def package(args, dest):
    info = json.loads((HERE / 'words.json').read_text(encoding='utf-8'), object_pairs_hook=release.unique)
    data, digest = release.load(args)
    release.require(info.keys() == data['cards'].keys() and len(info) == 500, '词表和候选图不一致')
    order = []
    for category in LABELS:
        selected = [word for word, item in info.items() if item['category'] == category]
        release.require(len(selected) == 125, f'{category} 分类数量不正确')
        order.extend(selected)

    def render(word):
        entry = data['cards'][word]
        release.require(entry['first_example'] == info[word]['first_example'] and
                        entry['expected_old_sha256'] is None and not entry['approved'], f'{word} 候选信息有变动')
        card = release.prepare(args.manifest.parent / 'cards', word, entry, data['model'])
        plain = release.memo.strip_word_layer(card.svg)
        release.require(plain and 'word-art' not in plain, f'{word} 缺少无字版本')
        # Avoid giving the answer away through the SVG's accessibility title.
        plain = re.sub(r'<title>.*?</title>', '<title>无字图卡</title>', plain, flags=re.S)
        return card.svg, plain

    gallery, decks = [], []
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['组别', '分类', '单词', '本句词义', '画面', '联想提示', '英文例句', '中文例句'])
    with zipfile.ZipFile(dest / '基础图卡500.zip', 'x', zipfile.ZIP_DEFLATED) as archive, ThreadPoolExecutor(4) as pool:
        for i, (word, (full, plain)) in enumerate(zip(order, pool.map(render, order), strict=True)):
            entry = data['cards'][word]
            label = LABELS[info[word]['category']]
            num = i // SIZE + 1
            if i % SIZE == 0:
                decks.append(dict(label=f'第 {num:02d} 组 · {label} · {SIZE} 词', cards=[]))
                key = release.sha(f'{digest}:{num}:{",".join(order[i:i+SIZE])}'.encode())
            archive.writestr(f'带英文/{word}.svg', full)
            archive.writestr(f'无字/{word}.svg', plain)
            row = dict(lemma=word, group=label, full=encode(full.encode()), plain=encode(plain.encode()),
                       sense=entry['sense_zh'], alt=entry['alt_zh'], hint=entry['hook_zh'], **entry['first_example'])
            gallery.append(row)
            exercise = {k: entry[k] for k in ('display', 'sense_zh', 'first_example', 'hook_zh', 'note_zh')}
            decks[-1]['cards'].append(dict(exercise, lemma=word, batch_sha256=key, plain=row['plain']))
            fields = [str(num), label, word, row['sense'], row['alt'], row['hint'], row['en'], row['zh']]
            writer.writerow(["'" + x if x.lstrip().startswith(('=', '@', '+', '-')) else x for x in fields])
        page = fill('gallery.html', '__GALLERY_JSON__', gallery)
        page = page.replace('</strong>', '</strong><a style="color:#12695c" href="看图想词.html">分组练习 ↗</a>', 1)
        files = {'图卡总览.html': page.encode(), '看图想词.html': practice_page(decks).encode(),
                 '单词清单.csv': table.getvalue().encode('utf-8-sig')}
        for name, content in files.items():
            archive.writestr(name, content)
            (dest / name).write_bytes(content)


if __name__ == '__main__':
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path, help='New output directory')
    cli.add_argument('--manifest', type=Path, default=HERE.parent / 'batches/basic-500/manifest.json')
    args = cli.parse_args()
    args.action, args.confirm_sha256 = 'preview', None
    if args.out.exists() or args.out.is_symlink():
        cli.error('Output directory already exists')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp) / 'bundle'
        dest.mkdir()
        package(args, dest)
        dest.rename(args.out)
