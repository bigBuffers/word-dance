"""Regenerate the school vocabulary set using the original local card studio."""
import argparse
from importlib import import_module
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CATEGORIES = {'phrases': 193, 'verbs': 190, 'concepts': 192, 'traits': 190}


def write_batch(out, group=None):
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    for category in ([group] if group else CATEGORIES):
        expected = {w for w, row in common.words.items() if row['category'] == category}
        before = set(common.cards)
        import_module(category).draw()
        mismatch = (set(common.cards) - before) ^ expected
        if mismatch or len(expected) != CATEGORIES[category]:
            raise ValueError(f'{category} word list mismatch: {sorted(mismatch)}')
    if not group and set(common.cards) != set(common.words):
        raise ValueError('Unknown category')
    release = 'finish-school-v1' + ('-' + group if group else '')
    data = dict(release_id=release, prompt_version='memo-1', model='codex-studio-kit', cards=common.cards)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest = Path(tmp) / 'batch'
        (dest / 'cards').mkdir(parents=True)
        for word, svg in common.art.items():
            (dest / 'cards' / (word.replace(' ', '_') + '.svg')).write_bytes(svg)
        (dest / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n',encoding='utf-8')
        dest.rename(out)
    print(f'{release}: {len(common.cards)} pending, {sum(map(len, common.art.values()))} bytes')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path, help='New output folder')
    cli.add_argument('--category', choices=CATEGORIES)
    args = cli.parse_args()
    os.umask(0o077)
    write_batch(args.out, args.category)
