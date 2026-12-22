"""Run from repository root. No publishing or Git operations."""
import json, os, subprocess as sp, sys, runpy
from pathlib import Path
import numpy as np
import yaml
from scipy.io import wavfile

A = Path('ammamma')
SK = Path('.claude/skills/faceless-shorts')
OUT = Path('out')
WORK = Path('ak-work')
STORY = os.getenv('STORY', 'fireflies')
if STORY not in ('fireflies','seed'):
    sys.exit('Unknown story')
brand = yaml.safe_load((A/'brand.yaml').read_text())
story = yaml.safe_load((A/f'{STORY}.yaml').read_text())
shots = story['shots']
if len(shots)!=10 or any(len(x)!=3 or x[2] not in ['flight','rain','mist','glow','swarm'] for x in shots):
    sys.exit('Expected ten narrated shots with supported effects')
WORK.mkdir(exist_ok=True)
OUT.mkdir(exist_ok=True)

def run(*cmd):
    sp.run(list(map(str,cmd)),check=True)

def ff(*cmd):
    run('ffmpeg','-loglevel','error','-y',*cmd)

def art():
    draw = runpy.run_path(str(SK/'styles/ai-animation/example/tools/scenes.py'))['cloudflare']
    for i,(_,scene,_) in enumerate(shots):
        prompt = ' '.join([scene+'.',brand['look'], 'Continuity reference, only include characters named in shot:',story['world']])
        try:
            data = draw(prompt,story['seed'])
        except Exception:
            sys.exit(f'Cloudflare failed on shot {i+1}. Voice generation has not started.')
        if not data:
            sys.exit('Empty illustration')
        src = WORK/f'{i}.png'
        src.write_bytes(data)
        ff('-i',src,'-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920',
           '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo',WORK/f'{i}.rgb')

def voice():
    helper=runpy.run_path(str(SK/'scripts/voice_te.py'))
    sr=helper['SR']
    parts=[shot[0] for shot in shots]
    clips=[]
    for i,line in enumerate(parts):
        try:
            raw,_=helper['synth'](line,dict(lang='te',el_model='eleven_v4'),
                                  parts[i-1] if i else None,parts[i+1] if i<9 else None)
        except Exception:
            sys.exit(f'Narration failed on line {i+1}. Check voice, model access and credits.')
        clip,_=helper['trim'](raw)
        if len(clip)<sr or not np.isfinite(clip).all() or np.std(clip)<.001:
            sys.exit(f'Invalid narration on line {i+1}')
        clips.append(clip)
    # Place silence between lines before making any small global tempo adjustment.
    speech=sum(map(len,clips))/sr
    gap=min(1.55,max(.22,(49-speech-.6)/10))
    seq=[np.zeros(int(.3*sr))]
    lines=[]
    for clip in clips:
        start=sum(map(len,seq))/sr
        lines.append(dict(start=start,end=start+len(clip)/sr))
        seq.extend([clip,np.zeros(int(gap*sr))])
    seq.append(np.zeros(int(.3*sr)))
    y=np.concatenate(seq)
    data=WORK/'data'
    data.mkdir(exist_ok=True)
    wavfile.write(data/'narration.wav',sr,(y/np.max(np.abs(y))*28000).astype(np.int16))
    (data/'lines.json').write_text(json.dumps(dict(duration=len(y)/sr,lines=lines)))

def score():
    sr=44100
    y=np.zeros(sr*50)
    chords=[[50,57,61,66,69],[47,54,57,62,66],[43,50,57,59,66],[45,52,59,61,64]]
    for i in range(25):
        chord=chords[i%4]
        for j,n in enumerate(chord+[chord[(i*3)%4+1]+12]):
            start=int(sr*(2*i+j*.084))
            t=np.arange(min(len(y)-start,4*sr))/sr
            p=2*np.pi*440*2**((n-69)/12)*t
            pluck=j==5
            env=(1-np.exp(-t*(130 if pluck else 5)))*np.exp(-t*(2 if pluck else 1))
            y[start:start+len(t)]+=.044*env*(np.sin(p)+.38*np.sin(p*(2.003 if pluck else 1.002)))
    y[-sr*2:]*=np.linspace(1,0,sr*2)
    wavfile.write(WORK/'bed.wav',sr,(32767*y).astype(np.int16))

def stamp(frame):
    s,cs=divmod(round(frame*100/30),100)
    return f'0:00:{s:02}.{cs:02}'

def render(preview=False):
    # Snap edits to pauses between spoken lines. Reserve the last second for the resolve.
    if preview:
        speed=1
        cuts=list(range(0,1501,150))
    else:
        timing=json.loads((WORK/'data/lines.json').read_text())
        lines=timing['lines']
        speed=timing['duration']/49
        if not .73<=speed<=1.24 or len(lines)!=10:
            sys.exit('Voice outside safe tempo range. Adjust script length instead of truncating speech.')
        cuts=[0]+[round(30*(a['end']+b['start'])/(2*speed)) for a,b in zip(lines,lines[1:])]+[1500]
    if any(b-a<36 for a,b in zip(cuts,cuts[1:])):
        sys.exit('Shot too short')
    ass="""[Script Info]
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans Telugu,68,&H00FFFFFF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,82,82,330,1
Style: Brand,Noto Sans Telugu,46,&H00A6E8FF,&H00FFFFFF,&H00170D0A,&H80000000,-1,0,0,0,100,100,0,0,1,2,1,8,50,50,135,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass+=f"Dialogue: 0,0:00:00.00,0:00:50.00,Brand,,0,0,0,,{brand['name']}\n"
    for i,(line,_,_) in enumerate(shots):
        ass+=f'Dialogue: 0,{stamp(cuts[i])},{stamp(cuts[i+1])},Caption,,0,0,0,,{{\\fad(120,100)}}{line}\n'
    (WORK/'titles.ass').write_text(ass)
    score()
    run('g++','-O3','-fopenmp',A/'camera.cpp','-o',WORK/'camera')
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30',
          '-i','-','-i',str(WORK/'bed.wav')]
    if not preview:
        args+=['-i',str(WORK/'data/narration.wav'),'-filter_complex',
               f'[2:a]atempo={speed},apad[v];[1:a][v]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]',
               '-map','0:v','-map','[a]']
    args+=['-vf','ass=ak-work/titles.ass,fade=in:d=0.35,fade=out:st=49.4:d=0.6',
           '-c:v','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p',
           '-c:a','aac','-movflags','+faststart','-t','50',str(OUT/'short.mp4')]
    with sp.Popen(args,stdin=sp.PIPE) as enc:
        for i,(_,_,effect) in enumerate(shots):
            with (WORK/f'{i}.rgb').open('rb') as src:
                sp.run([str(WORK/'camera'),str(cuts[i+1]-cuts[i]),str(i),effect,str(story['seed'])],
                       stdin=src,stdout=enc.stdin,check=True)
    if enc.returncode:
        sys.exit('Encoder failed')
    meta=dict(channel=brand['name'],title=story['title'],duration=50,story=STORY,
              narrated=not preview,frames=cuts,script=[s[0] for s in shots])
    meta["english"]=story["english"]
    (OUT/'meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2))
    verify()

def verify():
    mp4=OUT/'short.mp4'
    streams=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',mp4]))['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    audio=next(s for s in streams if s['codec_type']=='audio')
    if (video['width'],video['height'],int(video['nb_frames']),video['r_frame_rate'])!=(1080,1920,1500,'30/1'):
        sys.exit('Invalid video dimensions or frames')
    if any(abs(float(s['duration'])-50)>.024 for s in (video,audio)):
        sys.exit('Invalid duration')
    if not json.loads((OUT/'meta.json').read_text())['title']:
        sys.exit('No title')
    pcm=sp.check_output(['ffmpeg','-v','error','-i',mp4,'-vn','-ar','8000','-f','s16le','-'])
    if not pcm or np.std(np.frombuffer(pcm,dtype='<i2'))<185:
        sys.exit('Audio too quiet')
    print('Verified 1080x1920, 1500 frames, 50 seconds, audio and metadata')

if __name__=='__main__':
    {'art':art,'voice':voice,'render':render,'preview':lambda:render(True),'verify':verify}[sys.argv[1]]()
