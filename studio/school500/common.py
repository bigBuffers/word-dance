"""Share the original card geometry and word layer with the school vocabulary set."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from basic import common as _kit
from basic.common import rect, oval, path, group, close, start, end, cards, art

words = _kit.words = json.loads((HERE / 'words.json').read_text(encoding='utf-8'))
