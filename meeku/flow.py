"""The optional daily Google Flow clip, made by hand by the owner (free Flow credits are for manual use only).

  python meeku/flow.py waiting ID   exit 0 when this video has not been offered yet
  python meeku/flow.py offer ID     put the best picture and a ready prompt in the release flow-<ID>, and tell the owner
  python meeku/flow.py fetch ID     use the clip the owner added to that release, if there is a good one
  python meeku/flow.py problem TEXT tell the owner that something failed

A missing or unusable clip never stops the video: the shot is then a moving picture as before.
"""
import json, os, shutil, subprocess as sp, sys
from pathlib import Path
import yaml

A, OWNER = Path('meeku'), 'anilkumardvr'

def gh(*a): return sp.run(['gh',*a],check=True,capture_output=True,text=True).stdout
def repo(): return os.environ['GITHUB_REPOSITORY']
def tag(story): return f'flow-{story}'
def tell(title, text): gh('issue','create','--repo',repo(),'--title',title,'--body',f'@{OWNER} {text}')      # GitHub e-mails it

def plan(story):
    s = yaml.safe_load((A/'stories'/f'{story}.yaml').read_text(encoding='utf-8')); n = s['flow']['shot']
    return n, s['title'], s['english'][n-1], s['flow']['motion'].rstrip('. ')

def release(story):
    try: return json.loads(gh('release','view',tag(story),'--repo',repo(),'--json','assets'))
    except sp.CalledProcessError: return None

def offer(story):
    n, title, line, motion = plan(story); page = f'https://github.com/{repo()}/releases'
    shutil.copy(Path('mt-art')/story/f'{n:02}.png','flow-picture.png')
    prompt = (f'{motion}. Slow smooth camera push-in, one continuous shot with no cuts and no new objects. Keep the exact same 2D '
              'hand-painted animated film style, faces and clothes. No text, no speech.')
    text = (f'**{title}**, shot {n}: {line}\n\n1. Download **flow-picture.png** below.\n'
            f'2. In https://flow.google.com choose Video, Frames, 9:16, 720p, 6 seconds, x1. Put the picture in **Start**.\n'
            f'3. Paste this prompt and make the clip:\n\n```\n{prompt}\n```\n\n'
            f'4. Download the clip, [open this page for editing]({page}/edit/{tag(story)}), drop the file into the box for files '
            f'and press **Update release**. Any file name is fine.\n\nAdd it before about **7 pm Toronto time** on the day before {story}. '
            f'Without a clip the video is made with the normal picture.')
    gh('release','create',tag(story),'flow-picture.png','--repo',repo(),'--prerelease','--title',f'🎨 Flow clip: {title}','--notes',text)
    tell(f'🎨 Flow clip for {story}: {title}',f'the next video is ready for its Flow clip.\n\nPicture, prompt and upload: {page}/tag/{tag(story)}\n\n'
         'Busy today? Do nothing: the video is made with the normal picture.')
    print(f'Offered shot {n}')

def usable(f):
    """a vertical video of 2 to 30 seconds"""
    r = sp.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:format=duration','-of','json',str(f)],capture_output=True,text=True)
    try:
        d = json.loads(r.stdout); s = d['streams'][0]
        return s['height']>s['width']>=360 and 2<=float(d['format']['duration'])<=30
    except (ValueError,KeyError,IndexError): return False

def fetch(story):
    files = [a['name'] for a in (release(story) or {}).get('assets',[]) if a['name'].lower().endswith(('.mp4','.mov','.webm'))]
    if not files: print('No Flow clip today: using the picture'); return False
    box = Path('flow-in'); box.mkdir(exist_ok=True); out = A/'clips'/story/f'{plan(story)[0]:02}.mp4'
    for name in reversed(files):                     # the newest upload first
        gh('release','download',tag(story),'--repo',repo(),'--dir',str(box),'--clobber','-p',name)
        if not usable(box/name): print('::warning::The added clip is not a vertical video of 2 to 30 seconds'); continue
        out.parent.mkdir(parents=True,exist_ok=True)
        if sp.run(['ffmpeg','-v','error','-y','-i',str(box/name),'-an','-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p',str(out)]).returncode==0:
            print(f'Flow clip used for shot {out.stem}'); return True
        out.unlink(missing_ok=True)
    return False

if __name__=='__main__':
    what, arg = sys.argv[1], sys.argv[2]
    if what=='waiting': sys.exit(1 if release(arg) else 0)
    elif what=='offer': offer(arg)
    elif what=='problem': tell('⚠️ '+arg,f"{arg}. Details: https://github.com/{repo()}/actions/runs/{os.environ.get('GITHUB_RUN_ID','')}")
    elif what=='fetch':
        try: fetch(arg)
        except Exception as e: print(f'::warning::Flow clip skipped ({type(e).__name__}): using the picture')
    else: sys.exit('Unknown command')
