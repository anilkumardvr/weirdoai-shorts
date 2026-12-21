"""Release notes for the video: the description, tags and what to do next (copy-paste ready on a phone)."""
import json
from pathlib import Path

M = json.loads((Path(__file__).resolve().parent.parent / 'out/meta.json').read_text(encoding='utf-8'))
print("**Download:** tap `short.mp4` under Assets. Upload it as a Short, then run **Mark Short as uploaded**.\n")
print("### Title\n```\n" + M['title'] + "\n```\n")
print("### Description\n```\n" + M['description'] + "\n```\n")
print("### Tags\n```\n" + ', '.join(M['tags']) + "\n```")
