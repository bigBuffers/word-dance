"""Keep editorial examples separate from the read-only vocabulary snapshot."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
LABELS = {'new': '新增例句', 'edit': '规范写法', 'redirect': '已有规范词', 'note': '仅供辨析'}
SKIP = {'redirect', 'note'}


def distinct(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError('补例句清单中存在重复键')
    return data


def load(snapshot):
    entries = json.loads((HERE / 'supplements.json').read_text(encoding='utf-8'), object_pairs_hook=distinct)
    expected = {key for key, row in snapshot.items() if row['first_example'] is None}
    if expected != entries.keys():
        raise ValueError('补例句清单需要与原词库缺失项逐一对应')
    seen = set()
    for key, row in entries.items():
        word = row['word']
        if (row['route'] not in LABELS or not word.strip() or not row['meaning_en'].strip()
                or len(row['examples']) != 3 or len(set(row['collocations'])) != 2
                or not all(p.strip() for p in row['collocations'])):
            raise ValueError(f'{key} 的用法或例句不完整')
        if row['route'] == 'new':
            if word != snapshot[key]['display']:
                raise ValueError(f'{key} 的词形已经变化')
        elif not row['note'].strip():
            raise ValueError(f'{key} 缺少修订说明')
        match = re.compile(r'(?<![a-z])' + re.escape(word) + r'(?![a-z])', re.I | re.ASCII)
        for pair in row['examples']:
            en, zh = pair['en'], pair['zh']
            if (not match.search(en) or en.casefold() in seen or not 10 <= len(en) <= 240
                    or not re.search('[一-鿿]', zh) or not 2 <= len(zh) <= 200):
                raise ValueError(f'{key} 的例句重复、缺词或缺译文')
            seen.add(en.casefold())
    return entries


def resolved(entry, extra):
    if not extra:
        return entry
    result = dict(entry, display=extra['word'], first_example=extra['examples'][0])
    if result['display'] != entry['display']:
        # Letter indices from an older spelling cannot be used on a new one.
        result.pop('dance', None)
    return result
