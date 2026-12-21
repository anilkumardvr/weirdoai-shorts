"""Stop if this video's topic is already in published.txt (so running Publish twice can't upload it twice)."""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
topic = ' '.join(json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))['topic'].replace('|', '/').split()).lower()
for ln in (ROOT / 'published.txt').read_text(encoding='utf-8').splitlines():
    parts = [x.strip() for x in ln.split('|')]
    if len(parts) >= 2 and not ln.startswith('#') and parts[1].lower() == topic:
        sys.exit(f'::error::"{topic}" is already in published.txt ({parts[2] if len(parts) > 2 else ""}). Nothing to do.')
print(f'not published yet: {topic}')
