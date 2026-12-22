"""Markdown for the run summary page: download link, title, description, tags. Usage: python ci/summary.py <release url> <run id>"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
url = sys.argv[1]
run_id = sys.argv[2] if len(sys.argv) > 2 else ''
print(f"## {M['title']}\n")
if url:
    print(f"**▶ Download on your phone:** {url}  (tap `short.mp4`, and `metadata.txt` for the copy-paste text; "
          "also under **Artifacts** below)\n")
else:
    print("**▶ Download:** scroll down to **Artifacts** → `meeku-telusa-video` (the MP4 + metadata.txt). Kept 14 days.\n")
print(f"**Topic:** {M.get('topic', '')} · **Style:** {M.get('style', '')} · **Playlists:** {', '.join(M.get('playlists', []))}\n")
print(f"> ⚠️ {M.get('reminder', '')}\n")
print("**To upload:** download the video → upload it as a Short in the YouTube app, copying the title, description and "
      "tags below (or from `metadata.txt`). Then: Actions → **meeku-telusa-mark-uploaded** → Run workflow → `uploaded` "
      f"(or `skip` if you didn't use it). Run ID: `{run_id}`. If you do neither, tomorrow's run makes a new take of this topic.\n")
print("**Instagram:** Actions → **meeku-telusa-instagram** → Run workflow (`next peak time` queues it for the next India "
      "peak slot, `now` posts it straight away).\n")
if M.get('instagram_caption'): print("### Instagram caption\n```\n" + M['instagram_caption'] + "\n```\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("**Tags:** " + ', '.join(M['tags']) + "\n")
