"""Save the channel's own Instagram profile picture (name and picture only, read-only)."""
import json, os, sys, urllib.request, urllib.parse
sys.path.insert(0, 'ci')
import brand, instagram
tok = os.environ['IG_ACCESS_TOKEN']; uid = brand.load()['instagram']['user_id']
q = urllib.parse.urlencode({'fields': 'username,profile_picture_url', 'access_token': tok})
r = None
for base in dict.fromkeys([instagram.graph_for(tok), instagram.GRAPH_FB]):
    try:
        with urllib.request.urlopen(f'{base}/{uid}?{q}', timeout=60) as h: r = json.loads(h.read())
        if r.get('profile_picture_url'): break
    except urllib.error.HTTPError as e: print('HTTP', e.code, e.read().decode()[:200].replace(tok, '***'))
if not r or not r.get('profile_picture_url'): sys.exit('no picture returned')
print('account:', r['username'])
with urllib.request.urlopen(r['profile_picture_url'], timeout=60) as h: open('dp.jpg', 'wb').write(h.read())
from PIL import Image
print(Image.open('dp.jpg').size)
