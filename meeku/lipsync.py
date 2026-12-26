"""Lets a drawn character speak: one picture and its voice go to ElevenLabs (Creatify Aurora 2.0) and come back as a clip with moving lips.
  talk(picture, wav, target)   makes one clip; a clip that was made before is reused from ak-audio, so nothing is paid twice
  python meeku/lipsync.py test 2,8 FOLDER   out/lipsync.mp4: only these shots of STORY with the pictures in FOLDER, for the owner to look at"""
import base64, hashlib, json, os, subprocess as sp, sys, time, urllib.error, urllib.request
from pathlib import Path

API, KEPT = 'https://api.elevenlabs.io/v1/', Path('ak-audio')

def call(path, body=None):
    req = urllib.request.Request(API+path,json.dumps(body).encode() if body else None,{'xi-api-key':os.environ['ELEVENLABS_API_KEY'].strip(),'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=180) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: raise SystemExit(f'ElevenLabs lip-sync: HTTP {e.code} {e.read().decode(errors="replace")[:600]}') from None

def talk(picture, wav, target, resolution='720p'):
    img, snd = Path(picture).read_bytes(), Path(wav).read_bytes()
    kept = KEPT/('talk-'+hashlib.sha256(img+snd+resolution.encode()).hexdigest()[:24]+'.mp4')
    if not kept.is_file():
        inline = lambda data,kind: {'type':'inline_base64','content_base64':base64.b64encode(data).decode(),'mime_type':kind}
        job = call('flows/video',{'model_id':'creatify-aurora-2','resolution':resolution,'image':inline(img,'image/jpeg'),'audio':inline(snd,'audio/wav')})['id']
        for _ in range(120):
            time.sleep(8); got = call('flows/video/'+job)
            if got['status']=='completed': break
            if got['status']=='failed': raise SystemExit(f"Lip-sync failed: {got.get('failure_reason')} {got.get('error_message')}")
        else: raise SystemExit('Lip-sync took longer than 16 minutes')
        KEPT.mkdir(exist_ok=True)
        with urllib.request.urlopen(got['content_url'],timeout=300) as r: kept.write_bytes(r.read())
    Path(target).write_bytes(kept.read_bytes())

def join(shots, cuts, narration, sound, out, resolution):
    """shots: pictures; cuts: seconds where each one starts, and the end. Every clip gets exactly the length of its shot."""
    box = Path('ak-talk'); box.mkdir(exist_ok=True); names = []
    for i,(pic,a,b) in enumerate(zip(shots,cuts,cuts[1:])):
        sp.run(['ffmpeg','-v','error','-y','-ss',f'{a:.3f}','-t',f'{b-a:.3f}','-i',str(narration),'-ac','1','-ar','44100',str(box/f'{i}.wav')],check=True)
        sp.run(['ffmpeg','-v','error','-y','-i',str(pic),'-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920','-q:v','2',str(box/f'{i}.jpg')],check=True)
        t = time.time(); talk(box/f'{i}.jpg',box/f'{i}.wav',box/f'{i}-raw.mp4',resolution)
        print(f'Shot {i+1}: {b-a:.1f} s of video in {time.time()-t:.0f} s',sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,r_frame_rate,duration','-of','csv=p=0',str(box/f'{i}-raw.mp4')],text=True).split(),flush=True)
        n = round(b*30)-round(a*30)
        sp.run(['ffmpeg','-v','error','-y','-i',str(box/f'{i}-raw.mp4'),'-an','-vf','fps=30,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,tpad=stop=-1:stop_mode=clone','-frames:v',str(n),'-c:v','libx264','-crf','17','-pix_fmt','yuv420p',str(box/f'{i}.mp4')],check=True)
        names.append(f"file '{i}.mp4'")
    (box/'list.txt').write_text('\n'.join(names)); Path(out).parent.mkdir(exist_ok=True)
    sp.run(['ffmpeg','-v','error','-y','-f','concat','-i',str(box/'list.txt'),'-i',str(sound),'-map','0:v','-map','1:a','-c:v','libx264','-crf','20','-preset','medium','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(out)],check=True)

if __name__=='__main__' and sys.argv[1:2]==['test']:
    import make
    pick = [int(i) for i in sys.argv[2].split(',')]; pics = [next(iter(sorted(Path(sys.argv[3]).glob(f'{i:02}.*')))) for i in pick]
    Path('ak-talk').mkdir(exist_ok=True); script = Path('ak-talk/script.txt')
    script.write_text('test\n\n'+'\n'.join(make.story['shots'][i-1][0] for i in pick)+'\n\nsounds: {}\n',encoding='utf-8')
    os.environ.update(APPROVED=str(script),ONLY=','.join(str(i+1) for i in range(len(pick)))); make.sample()
    lines = json.loads((make.WORK/'lines.json').read_text())['lines']
    if os.environ.get('RESOLUTION')=='voice only':
        for f in ('narration.wav','lines.json'): (make.OUT/f).write_bytes((make.WORK/f).read_bytes())
        sys.exit()
    join(pics,[0]+[l[0]-.05 for l in lines[1:len(pick)+1]],make.WORK/'narration.wav',make.OUT/'sample.mp3',make.OUT/'lipsync.mp4',os.environ.get('RESOLUTION') or '720p')
