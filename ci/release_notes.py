"""Release notes for the video: title, description, tags, playlists and what to do next (copy-paste ready on a phone)."""
import json
from pathlib import Path

M = json.loads((Path(__file__).resolve().parent.parent / 'out/meta.json').read_text(encoding='utf-8'))
print("**Download:** tap `short.mp4` under Assets (`metadata.txt` has all the text below). Upload it as a Short, then run "
      "**meeku-telusa-mark-uploaded**.\n")
print(f"> ⚠️ {M.get('reminder', '')}\n")
print("### Title\n```\n" + M['title'] + "\n```\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("### Tags\n```\n" + ', '.join(M['tags']) + "\n```\n")
print(f"**Playlists:** {', '.join(M.get('playlists', []))} · **Category:** {M.get('category_id', '')} (Education)")
