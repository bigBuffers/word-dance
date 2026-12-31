"""Generate the local pilot from frozen public example sentences. No database or service access."""
import argparse
from importlib import import_module
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common

CATEGORIES = ('food', 'nature', 'indoor', 'concepts')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path, help='New output folder')
    cli.add_argument('--category', choices=CATEGORIES, help='Render one group for inspection')
    args = cli.parse_args()
    os.umask(0o077)
    if args.out.exists() or args.out.is_symlink():
        cli.error('Output directory already exists')
    for category in ([args.category] if args.category else CATEGORIES):
        expected = {w for w, row in common.words.items() if row['category'] == category}
        before = set(common.cards)
        import_module(category).draw()
        mismatch = (set(common.cards) - before) ^ expected
        if mismatch or len(expected) != 25:
            cli.error(f'{category} word list mismatch: {sorted(mismatch)}')
    if not args.category and set(common.cards) != set(common.words):
        cli.error('Unrecognized category in words.json')
    release = 'basic-100-v1' + ('-' + args.category if args.category else '')
    data = dict(release_id=release, prompt_version='memo-1', model='codex-studio-kit', cards=common.cards)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        dest = Path(tmp) / 'batch'
        (dest / 'cards').mkdir(parents=True)
        for word, svg in common.art.items():
            (dest / 'cards' / (word + '.svg')).write_bytes(svg)
        (dest / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        dest.rename(args.out)
    print(f'{release}: {len(common.cards)} pending, {sum(map(len, common.art.values()))} bytes')


if __name__ == '__main__':
    main()
