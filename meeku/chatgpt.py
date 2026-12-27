"""Pictures through Codex, using the owner's ChatGPT plan (no API key, no API billing).

Codex saves pictures under CODEX_HOME/generated_images. This module collects them there
instead of trusting the agent to copy files, so Codex can stay in a read-only sandbox.
"""

import os
import re
import subprocess as sp
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path(os.getenv('CODEX_HOME') or Path.home() / '.codex')
TYPES = {'.png', '.jpg', '.jpeg', '.webp'}
RULES = 'Use $imagegen to create exactly ONE image, then stop. Do not run commands or write files. '
SHAPE = 'Tall vertical 9:16 portrait composition.'  # make.py sets WIDE for a widescreen story
WIDE = 'Wide horizontal 16:9 landscape composition (1536x1024 or wider), the subject inside the middle band so that the top and bottom can be trimmed.'

TOGETHER = False  # several at once (together): a picture is then found by its Codex session


def pictures():
    return {f for f in (HOME / 'generated_images').rglob('*') if f.suffix.lower() in TYPES and f.stat().st_size > 20000}


def tail(text):
    """The end of Codex's reply for the log, with anything that looks like a key or token removed."""
    return re.sub(r'[A-Za-z0-9_\-.+/=]{32,}', '[hidden]', text.strip())[-900:]


def ask(prompt, dest, refs=()):
    """Create one picture at dest. Existing pictures are kept, so a rerun continues where it stopped."""
    if dest.is_file():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Only what Codex needs: no other service credentials reach it.
    env = {k: os.environ[k] for k in ('PATH', 'HOME', 'LANG', 'TMPDIR') if k in os.environ}
    env['CODEX_HOME'] = str(HOME.resolve())
    cmd = ['codex', 'exec', '--sandbox', 'read-only', '--skip-git-repo-check']
    for r in refs:
        cmd += ['--image', str(Path(r).resolve())]
    for attempt in range(2):
        before = pictures()
        try:
            r = sp.run([*cmd, '-'], input=prompt, text=True, capture_output=True, env=env, timeout=600)
            reply = r.stderr + '\n' + r.stdout
            text = reply.lower()
        except sp.TimeoutExpired:
            reply = text = 'timed out'
        except FileNotFoundError:
            sys.exit('Codex is not installed')
        new = sorted(pictures() - before, key=lambda f: f.stat().st_mtime)
        if TOGETHER and new:
            who = re.search(r'session id:\s*([0-9a-f-]{8,})', text)
            mine = [f for f in new if who and who[1] in f.as_posix()]
            if not mine and r.returncode == 0 and not re.search('limit|error|40[13]', text):
                raise LookupError(dest.stem)
            new = mine
        if new:
            dest.write_bytes(new[-1].read_bytes())
            return
        print(f'No picture for {dest.stem} (try {attempt + 1}). ChatGPT said:\n{tail(reply)}', flush=True)
        if 'usage limit' in text:
            sys.exit('ChatGPT plan limit reached. Finished pictures are kept: rerun after the limit resets.')
        if 'image generation failed: http 403' in text:
            sys.exit(
                'ChatGPT refused to draw (403). This usually means the signed-in account has no paid plan now: check the '
                'plan at chatgpt.com, then repeat the ChatGPT sign-in steps in README.'
            )
        if '401 unauthorized' in text or 'not logged in' in text or 'sign in again' in text or 'refresh token' in text:
            sys.exit('ChatGPT sign-in has expired. Repeat the ChatGPT sign-in steps in README.')
    sys.exit(f'ChatGPT returned no picture for {dest.stem}')


def draw(name, scene, people, look, presenter, folder):
    """one picture of the video. The presenter's picture goes along every time, so he always looks the same."""
    sheet = folder / 'characters.png'
    ask(
        f'{RULES}{SHAPE}\nCharacter reference sheet for an animated explainer video, on a plain background, no labels: every character below, full body and face. '
        f'The attached image is THE PRESENTER: keep him exactly as he is and draw the others in the same style.\nCharacters: {people}\nStyle: {look}',
        sheet,
        [presenter],
    )
    shot = folder / f'{name}.png'
    shape = (
        'Tall vertical 9:16 portrait composition.' if name == 'tall' else SHAPE
    )  # the Instagram cover of a widescreen story
    ask(
        f'{RULES}{shape}\nFilm still, one continuous full-frame scene, not a collage or a sheet.\nScene: {scene}.\n'
        'The first attached image is THE PRESENTER, the second is the character sheet. Match those faces, clothes, colours and painting style exactly, but show only the characters and objects this scene names. '
        'If it names none of them, show the subject alone.\n'
        f'Characters: {people}\nStyle: {look}\nNo text, letters, numbers, borders or logos.',
        shot,
        [presenter, sheet],
    )
    return shot


def together(jobs, seconds, workers=4):
    """runs the drawing jobs several at a time. False = the time is up (the small machine stops after 15 minutes): a new run goes on"""
    global TOGETHER
    start = time.monotonic()

    def one(job):
        if time.monotonic() - start > seconds:
            return False
        job()
        return True

    if not jobs:
        return True
    done = [one(jobs[0])]  # alone: it makes the character sheet, and ChatGPT renews the sign-in here if it has to
    TOGETHER = True
    try:
        with ThreadPoolExecutor(workers) as pool:
            waiting = [pool.submit(one, j) for j in jobs[1:]]
            try:
                done += [w.result() for w in waiting]
            except (LookupError, SystemExit):  # the limit: no new pictures, the ones being drawn are kept
                for w in waiting:
                    w.cancel()
                raise
    except LookupError:
        TOGETHER = False
        print('::warning::Codex no longer names its pictures by session: drawing one after the other')
        done = [one(j) for j in jobs]
    finally:
        TOGETHER = False
    return all(done)
