"""Send the approved Short to the Zapier webhook, which uploads it to YouTube. Usage: python ci/publish.py <video url>

Fields sent (map them in the Zap's "YouTube: Upload Video" step):
  video_url, title, description, tags (comma-separated), category_id, privacy, made_for_kids ("false"), language
"""
import json, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
hook = os.environ.get('ZAPIER_HOOK_URL', '').strip()
if not hook.startswith('https://hooks.zapier.com/'):
    sys.exit('::error::ZAPIER_HOOK_URL secret is missing or is not a hooks.zapier.com URL')
M = json.loads((ROOT / 'out/meta.json').read_text(encoding='utf-8'))
desc = M['description'] if '#shorts' in M['description'].lower() else M['description'].rstrip() + '\n\n#shorts'
body = {
    'video_url': sys.argv[1],
    'title': M['title'][:100],
    'description': desc[:4900],
    'tags': ','.join(t.lstrip('#') for t in M['tags'])[:450],
    'category_id': str(M.get('category_id', '27')),
    'privacy': os.environ.get('PRIVACY', 'public'),
    'made_for_kids': 'false',
    'language': 'te',
}
req = urllib.request.Request(hook, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
with urllib.request.urlopen(req, timeout=60) as r:
    print(f'Zapier answered {r.status}: {r.read().decode()[:300]}')
print(f"Sent to YouTube via Zapier: {body['title']} ({body['privacy']}). The upload itself happens in Zapier; check the Zap's history if it doesn't appear.")
