"""Bundle the validated local SVGs and captions for private review. No database access."""
from pathlib import Path
import argparse
import csv
import io
import json
import os
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'scripts'))
import image_release as release
from image_review import encode, fill

LABELS = dict(food="食物与食材", nature="自然与天气", indoor="家居与物件", concepts="数量与生活")


def package(args, dest):
    info = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
    data, _ = release.load(args)
    release.require(info.keys() == data['cards'].keys(), '词表和候选图不一致')
    rows = []
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['分类', '单词', '本句词义', '画面', '联想提示', '英文例句', '中文例句'])
    with zipfile.ZipFile(dest / '基础图卡100.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for word, entry in data['cards'].items():
            release.require(entry['first_example'] == info[word]['first_example'], f'{word} 例句有变动')
            card = release.prepare(args.manifest.parent / 'cards', word, entry, data['model'])
            plain = release.memo.strip_word_layer(card.svg)
            release.require(plain and 'word-art' not in plain, f'{word} 缺少无字版本')
            archive.writestr(f'带英文/{word}.svg', card.svg)
            archive.writestr(f'无字/{word}.svg', plain)
            label = LABELS[info[word]['category']]
            rows.append(dict(lemma=word, group=label, full=encode(card.svg.encode()), plain=encode(plain.encode()),
                             sense=entry['sense_zh'], alt=entry['alt_zh'], hint=entry['hook_zh'], **entry['first_example']))
            fields = [label, word, entry['sense_zh'], entry['alt_zh'], entry['hook_zh'],
                      entry['first_example']['en'], entry['first_example']['zh']]
            writer.writerow(["'" + x if x.lstrip().startswith(('=', '@', '+', '-')) else x for x in fields])
        sheet = table.getvalue().encode('utf-8-sig')
        archive.writestr('单词清单.csv', sheet)
        (dest / '单词清单.csv').write_bytes(sheet)
        (dest / '图卡总览.html').write_text(fill('gallery.html', '__GALLERY_JSON__', rows), encoding='utf-8')


if __name__ == '__main__':
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path, help='New output directory')
    cli.add_argument('--manifest', type=Path, default=HERE.parent / 'batches/basic-100/manifest.json')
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
