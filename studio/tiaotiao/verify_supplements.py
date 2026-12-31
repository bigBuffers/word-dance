"""Exercise new examples and the image/first-example guard on a fresh in-memory seed."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / 'backend'), str(ROOT / 'scripts')]
import supplements
from wd import db, seed
from wd.ai import content
from wd.clock import now_iso
from image_release import inspect
from migrate_learning_content import validate_content


def check(condition, key):
    if not condition:
        raise ValueError(key)


def verify(batches, conn):
    snapshot = json.loads((HERE / 'words.json').read_text())
    additions = supplements.load(snapshot)
    cards = json.loads((batches / 'tiaotiao-drafts/review.json').read_text())['cards']
    check(cards.keys() == additions.keys(), '补充清单与图卡范围不同')
    db.run_migrations(conn)
    seed.import_seed(conn, str(ROOT / 'data/seed/vocab.jsonl.gz'))
    totals = Counter()
    for key, item in additions.items():
        row = dict(conn.execute("SELECT * FROM words WHERE lemma = ? AND source='seed'", (key,)).fetchone())
        card, word, route = cards[key], item['word'], item['route']
        check(row['display'] == snapshot[key]['display'] and row['active_content_id'] is None, key)
        check(card['display'] == word and card['first_example'] == item['examples'][0] and not card['approved'], key)
        totals[route] += 1
        if route == 'note':
            continue
        if route != 'new':
            other = conn.execute('SELECT id FROM words WHERE lemma = ?', (word.lower(),)).fetchone()
            if route == 'redirect':
                check(other and other['id'] != row['id'], key)
                continue
            check(not other or other['id'] == row['id'], key)
            # Simulate the proposed display only on the disposable seed. A real
            # headword correction also needs its own review of aliases and audio.
            conn.execute('UPDATE words SET display=? WHERE id=?', (word, row['id']))
            row['display'] = word
        else:
            check(row['display'] == word, key)
        candidate = dict(word=word, valid=True, meaning_en=item['meaning_en'], meaning_zh=card['sense_zh'],
                         examples=item['examples'], collocations=item['collocations'], mnemonic_zh=card['hook_zh'],
                         image_keywords=[word], image_alt_zh=card['alt_zh'], difficulty=item['difficulty'])
        cleaned, error = content.validate_item(candidate, row, [], last_attempt=False)
        check(cleaned and cleaned['examples'] == item['examples'] and cleaned['collocations'] == item['collocations']
              and cleaned['image_alt_zh'] == card['alt_zh'], f'{key} 校验失败 {error}')
        cid, version = content.store_content(conn, row, cleaned, model='codex-studio-kit',
                                             cost_share=0, call_id=None, now=now_iso(), force=False)
        stored = conn.execute('SELECT version,prompt_version,model,content_json,created_at FROM word_contents WHERE id=?',
                              (cid,)).fetchone()
        check(version == 1 and validate_content(dict(stored, difficulty=item['difficulty']), word) == 3, key)
        inspect(conn, None, key, card, None, False)
    check(conn.execute('PRAGMA foreign_key_check').fetchone() is None, '外键检查失败')
    check(conn.execute('SELECT count(*) FROM word_contents').fetchone()[0] == totals['new'] + totals['edit'], '条数不符')
    print('内存验证完成', dict(totals))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batches', type=Path, default=HERE.parent / 'batches')
    with closing(db.connect(':memory:')) as connection:
        verify(parser.parse_args().batches, connection)
