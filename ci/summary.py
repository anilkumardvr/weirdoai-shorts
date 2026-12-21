"""Markdown for the run summary page: preview link, title, description, script. Usage: python ci/summary.py <preview url>"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
url = sys.argv[1]
print(f"## {M['title']}\n")
print(f"**▶ Watch the preview:** {url}  (link expires in 72 h; the video is also under Artifacts)\n")
print(f"**Topic:** {M.get('topic', '')} · **Style:** {M.get('style', '')}\n")
print("If it looks right, approve the **publish** job above to upload it. Reject it to skip (the topic stays in the queue).\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("**Tags:** " + ', '.join(M['tags']) + "\n")
if M.get('script'):
    print("### Script (Telugu → English)\n")
    for ln in M['script']: print(f"- {ln.get('te', '')}  \n  _{ln.get('en', '')}_")
if M.get('sources'):
    print("\n### Sources\n" + '\n'.join(f'- {s}' for s in M['sources']))
