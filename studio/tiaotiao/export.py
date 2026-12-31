"""Export the local Tiaotiao gallery and study decks. No database or network access."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'tools')]
import check
import supplements
from rabbit import rabbit

_, MEMO = check.load_backend()
STAGES = {4: '四级', 5: '六级', None: '课标外'}
FILES = ('图卡总览.html', '看图想词.html', '抽象词对照.html', 'Fluent-MIT.txt', 'Unicode-LICENSE.txt')
SOURCES = [('tiaotiao', 'manifest.json'), ('tiaotiao-drafts', 'review.json')]


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError('清单键重复')
    return result


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def entries(batches, additions):
    info = load(HERE / 'words.json')
    pending = {}
    for name, manifest in SOURCES:
        folder = batches / name
        for key, card in load(folder / manifest)['cards'].items():
            if key not in info or key in pending or not re.fullmatch(r"[a-z .'-]+", key):
                raise ValueError(f'词条无效或重复 {key!r}')
            resolved = supplements.resolved(info[key], additions.get(key))
            for field in ['display', 'first_example']:
                if resolved[field] != card[field]:
                    raise ValueError(f'{key} 的 {field} 与词表不符')
            if (key in additions) != (manifest == 'review.json'):
                raise ValueError(f'{key} 的例句状态与清单类型不符')
            pending[key] = (folder / 'cards' / (key.replace(' ', '_') + '.svg'), card)
    if not pending:
        raise ValueError('没有可供导出的图卡')
    number = 0
    for stage, label in STAGES.items():
        keys = [w for w in info if w in pending and info[w]['stage'] == stage]
        count = (len(keys) + 23) // 24
        for part in range(count):
            number += 1
            start, stop = (round(i * len(keys) / count) for i in (part, part + 1))
            for key in keys[start:stop]:
                yield key, label, number, *pending.pop(key)
    if pending:
        raise ValueError(f'未识别的学段 {list(pending)[:5]}')


def without_text(svg, key):
    plain = MEMO.strip_word_layer(svg)
    if not plain or 'word-art' in plain:
        raise ValueError(f'{key} 无法去除英文词层')
    plain, titles = re.subn(r'<title>.*?</title>', '<title>无字图卡</title>', plain, flags=re.S)
    if titles != 1:
        raise ValueError(f'{key} 的 SVG 标题异常')
    return plain


def write_pair(source, key, card, dest):
    raw = source.read_bytes()
    if source.is_symlink() or len(raw) > MEMO.MAX_BYTES or hashlib.sha256(raw).hexdigest() != card['sha256']:
        raise ValueError(f'{key} 的 SVG 文件或摘要异常')
    plain = without_text(raw.decode('utf-8'), key)
    with (dest / '带英文' / (key + '.svg')).open('xb') as f:
        f.write(raw)
    with (dest / '无字' / (key + '.svg')).open('x', encoding='utf-8') as f:
        f.write(plain)


def csv_file(path, columns, rows):
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        for cells in rows:
            writer.writerow(["'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v for v in cells])


def js_file(path, name, data):
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    path.write_text('const ' + name + ' = ' + raw + ';\n', encoding='utf-8')


def export_audit(dest, rows):
    # Rebuild the original pictures from the recorded recipes. Require a byte-for-byte
    # match before showing an earlier version in the comparison.
    by_key = {row['key']: row for row in rows}
    audit = load(HERE / 'audit.json')
    pairs = [(k, detail) for k, detail in audit.items() if k in by_key]
    cards = []
    if pairs:
        import generate
        generate.init_worker()
        (dest / '对照原图').mkdir()
    for key, detail in pairs:
        row = by_key[key]
        changed = 'before' in detail
        current = (dest / '带英文' / (key + '.svg')).read_bytes()
        if (hashlib.sha256(current).hexdigest() != detail['old_sha256']) != changed:
            raise ValueError(f'{key} 图片与抽查记录不一致')
        if changed:
            _, old, _, errors = generate.build((key, (detail['before'], row['sense'], row['hint'])))
            if not old or hashlib.sha256(old.encode()).hexdigest() != detail['old_sha256']:
                raise ValueError(f'{key} 原图复现失败 {errors}')
            plain = without_text(old, key)
            if plain == (dest / '无字' / (key + '.svg')).read_text(encoding='utf-8'):
                raise ValueError(f'{key} 无字画面未变化')
            (dest / '对照原图' / (key + '.svg')).write_text(plain, encoding='utf-8')
        cards.append(dict(row, changed=changed, category=detail['category'], first=detail['first'], why=detail['why']))
    js_file(dest / 'assets' / 'abstract.js', 'audit', cards)
    csv_file(dest / '抽象词抽查.csv', ['词条','词义','类别','原图第一联想','处理','评语','当前联想提示'],
             ([r['word'],r['sense'],r['category'],r['first'],'重画' if r['changed'] else '保留',
               r['why'],r['hint']] for r in cards))


def export_rows(dest, assets, batches):
    additions = supplements.load(load(HERE / 'words.json'))
    rows, index, pairs = [], [], []
    for key, stage, group, source, card in entries(batches, additions):
        write_pair(source, key, card, dest)
        eg = card['first_example']
        row = dict(key=key, stage=stage, group=group, word=card['display'], sense=card['sense_zh'],
                   hint=card['hook_zh'], alt=card['alt_zh'], en=eg['en'], zh=eg['zh'], label='原词库首句')
        if key in additions:
            data = additions[key]
            label = supplements.LABELS[data['route']]
            skip = data['route'] in supplements.SKIP
            row.update(label=label, route=data['route'], skip=skip, note=data['note'],
                       rest=data['examples'][1:], phrases=data['collocations'])
            for n, ex in enumerate(data['examples'], 1):
                pairs.append([key,row['word'],row['sense'],stage,str(n),ex['en'],ex['zh'],
                              data['meaning_en'],' / '.join(data['collocations']),label,data['note']])
        rows.append(row)
        index.append(['' if row.get('skip') else str(group), stage, row['word'], row['sense'], row['hint'],
                      row['alt'], row['en'], row['zh'], row['label'], key])
    csv_file(dest / '单词清单.csv',
             ['组别','学段','词条','词义','联想提示','画面','英文例句','中文例句','依据','原词头'],index)
    csv_file(dest / '新增例句.csv',
             ['原词头','建议词形','词义','学段','序号','英文例句','中文例句','英文释义','常用搭配','处理','备注'],pairs)
    js_file(assets / 'words.js', 'words', rows)
    export_audit(dest, rows)
    print(len(rows), '张，', len(pairs), '组新增双语例句，', sum(1 for r in rows if r.get('skip')), '张不进入练习')
    return len(rows)


def build(batches, dest):
    assets = dest / 'assets'
    for folder in [assets, dest / '带英文', dest / '无字']:
        folder.mkdir(parents=True)
    for name in FILES:
        shutil.copyfile(HERE / name, dest / name)
    for name in ['cards.css', 'cards.js']:
        shutil.copyfile(HERE / name, assets / name)
    for pose in ['inspect', 'cheer']:
        body = rabbit(pose=pose, flip=True)
        (assets / (pose + '.svg')).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-116 -128 232 252">' + body + '</svg>',
            encoding='utf-8')
    count = export_rows(dest, assets, batches)
    archive = dest / f'跳跳图卡{count}.zip'
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(dest.rglob('*')):
            if path.is_file() and path != archive:
                z.write(path, path.relative_to(dest))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError('压缩包校验失败')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batches', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    if args.out.exists() or args.out.is_symlink():
        parser.error('请选择尚不存在的输出目录')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp) / 'gallery'
        build(args.batches, dest)
        dest.rename(args.out)
    print(args.out / '图卡总览.html')


if __name__ == '__main__':
    main()
