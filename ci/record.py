"""One published.txt line for the video in out/: "date | topic | title" (title marked SKIPPED when skipped)."""
import datetime, json, sys
from pathlib import Path

M = json.loads((Path(__file__).resolve().parent.parent / 'out/meta.json').read_text(encoding='utf-8'))
clean = lambda s: ' '.join(str(s).replace('|', '/').split())
title = clean(M['title']) if sys.argv[1] in ('publish', 'uploaded') else 'SKIPPED'
print(f"{datetime.date.today()} | {clean(M['topic'])} | {title}")
