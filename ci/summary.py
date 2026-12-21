"""Markdown for the run summary page: preview link, title, description, script. Usage: python ci/summary.py <preview url> <run id>"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
url = sys.argv[1]
run_id = sys.argv[2] if len(sys.argv) > 2 else ''
print(f"## {M['title']}\n")
print(f"**▶ Watch the preview:** {url}  (link expires in 72 h; the video is also under Artifacts)\n")
print(f"**Topic:** {M.get('topic', '')} · **Style:** {M.get('style', '')}\n")
print(f"**To upload it:** Actions → **Publish approved Short** → Run workflow → action **publish** (run ID `{run_id}`, or leave it empty for the latest). "
      "Don't like it? Run it with action **skip**, or just wait: tomorrow's run makes a new take of the same topic.\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("**Tags:** " + ', '.join(M['tags']) + "\n")
if M.get('script'):
    print("### Script (Telugu → English)\n")
    for ln in M['script']: print(f"- {ln.get('te', '')}  \n  _{ln.get('en', '')}_")
if M.get('sources'):
    print("\n### Sources\n" + '\n'.join(f'- {s}' for s in M['sources']))
