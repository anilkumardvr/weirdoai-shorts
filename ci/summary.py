"""Markdown for the run summary page: preview link, title, description, script. Usage: python ci/summary.py <preview url> <run id>"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
url = sys.argv[1]
run_id = sys.argv[2] if len(sys.argv) > 2 else ''
print(f"## {M['title']}\n")
if url:
    print(f"**▶ Watch / download:** {url}  (link expires in 72 h; the video is also under **Artifacts** below)\n")
else:
    print("**▶ Download:** scroll down to **Artifacts** → `short` (a zip with short.mp4 and meta.json). Kept 14 days.\n")
print(f"**Topic:** {M.get('topic', '')} · **Style:** {M.get('style', '')}\n")
print("**To upload:** download the video (link above or Artifacts) → upload it as a Short in the YouTube app, "
      "copying the title, description and tags below. Then: Actions → **Mark Short as uploaded** → Run workflow → `uploaded` "
      f"(or `skip` if you didn't use it). Run ID: `{run_id}`. If you do neither, tomorrow's run makes a new take of this topic.\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("**Tags:** " + ', '.join(M['tags']) + "\n")
if M.get('script'):
    print("### Script (Telugu → English)\n")
    for ln in M['script']: print(f"- {ln.get('te', '')}  \n  _{ln.get('en', '')}_")
if M.get('sources'):
    print("\n### Sources\n" + '\n'.join(f'- {s}' for s in M['sources']))
