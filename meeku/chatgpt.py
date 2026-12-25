"""Pictures through Codex, using the owner's ChatGPT plan (no API key, no API billing).

Codex saves pictures under CODEX_HOME/generated_images. This module collects them there
instead of trusting the agent to copy files, so Codex can stay in a read-only sandbox.
"""
import os, re, subprocess as sp, sys
from pathlib import Path

HOME = Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')
TYPES = {'.png','.jpg','.jpeg','.webp'}
RULES = 'Use $imagegen to create exactly ONE image, then stop. Do not run commands or write files. '
SHAPE = 'Tall vertical 9:16 portrait composition.'          # make.py sets WIDE for a widescreen story
WIDE = 'Wide horizontal 16:9 landscape composition (1536x1024 or wider), the subject inside the middle band so that the top and bottom can be trimmed.'

def pictures():
    return {f for f in (HOME/'generated_images').rglob('*') if f.suffix.lower() in TYPES and f.stat().st_size>20000}

def tail(text):
    """The end of Codex's reply for the log, with anything that looks like a key or token removed."""
    return re.sub(r'[A-Za-z0-9_\-.+/=]{32,}','[hidden]',text.strip())[-900:]

def ask(prompt, dest, refs=()):
    """Create one picture at dest. Existing pictures are kept, so a rerun continues where it stopped."""
    if dest.is_file(): return
    dest.parent.mkdir(parents=True,exist_ok=True)
    # Only what Codex needs: no other service credentials reach it.
    env = {k:os.environ[k] for k in ('PATH','HOME','LANG','TMPDIR') if k in os.environ}
    env['CODEX_HOME'] = str(HOME.resolve())
    cmd = ['codex','exec','--sandbox','read-only','--skip-git-repo-check']
    for r in refs: cmd += ['--image',str(Path(r).resolve())]
    for attempt in range(2):
        before = pictures()
        try:
            r = sp.run([*cmd,'-'],input=prompt,text=True,capture_output=True,env=env,timeout=600)
            reply = r.stderr+'\n'+r.stdout; text = reply.lower()
        except sp.TimeoutExpired:
            reply = text = 'timed out'
        except FileNotFoundError:
            sys.exit('Codex is not installed')
        new = sorted(pictures()-before,key=lambda f:f.stat().st_mtime)
        if new:
            dest.write_bytes(new[-1].read_bytes())
            return
        print(f'No picture for {dest.stem} (try {attempt+1}). ChatGPT said:\n{tail(reply)}',flush=True)
        if 'usage limit' in text:
            sys.exit('ChatGPT plan limit reached. Finished pictures are kept: rerun after the limit resets.')
        if 'image generation failed: http 403' in text:
            sys.exit('ChatGPT refused to draw (403). This usually means the signed-in account has no paid plan now: check the '
                     'plan at chatgpt.com, then repeat the ChatGPT sign-in steps in README.')
        if '401 unauthorized' in text or 'not logged in' in text or 'sign in again' in text or 'refresh token' in text:
            sys.exit('ChatGPT sign-in has expired. Repeat the ChatGPT sign-in steps in README.')
    sys.exit(f'ChatGPT returned no picture for {dest.stem}')

def draw(name, scene, people, look, presenter, folder):
    """one picture of the video. The presenter's picture goes along every time, so he always looks the same."""
    sheet = folder/'characters.png'
    ask(f"{RULES}{SHAPE}\nCharacter reference sheet for an animated explainer video, on a plain background, no labels: every character below, full body and face. "
        f"The attached image is THE PRESENTER: keep him exactly as he is and draw the others in the same style.\nCharacters: {people}\nStyle: {look}",sheet,[presenter])
    shot = folder/f'{name}.png'
    ask(f"{RULES}{SHAPE}\nFilm still, one continuous full-frame scene, not a collage or a sheet.\nScene: {scene}.\n"
        "The first attached image is THE PRESENTER, the second is the character sheet. Match those faces, clothes, colours and painting style exactly, but show only the characters and objects this scene names. "
        "If it names none of them, show the subject alone.\n"
        f"Characters: {people}\nStyle: {look}\nNo text, letters, numbers, borders or logos.",shot,[presenter,sheet])
    return shot
