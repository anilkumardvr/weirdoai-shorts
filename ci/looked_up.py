"""Did the reviewer really open sources? Counts the successful web lookups in the claude-code-action execution log.
Usage: python ci/looked_up.py <execution_file>   -> prints ok=yes when there were at least two, else ok=no"""

import json
import sys
from pathlib import Path


def lookups(items):
    asked, good = set(), 0
    for x in items:
        body = (x.get('message') or {}).get('content') if isinstance(x, dict) else None
        for c in body if isinstance(body, list) else []:
            if not isinstance(c, dict):
                continue
            if c.get('type') == 'tool_use' and c.get('name') in ('WebFetch', 'WebSearch'):
                asked.add(c.get('id'))
            if c.get('type') == 'tool_result' and c.get('tool_use_id') in asked and not c.get('is_error'):
                good += 1
    return good


if __name__ == '__main__':
    p = Path(sys.argv[1] if len(sys.argv) > 1 else '')
    try:
        n = lookups(json.loads(p.read_text(encoding='utf-8')))
    except (OSError, ValueError):
        n = 0
    print('ok=yes' if n >= 2 else 'ok=no')
    print(f'{n} lookups', file=sys.stderr)
