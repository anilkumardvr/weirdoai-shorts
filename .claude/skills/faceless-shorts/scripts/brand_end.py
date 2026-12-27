"""Add the channel branding to a finished video of a code-drawn style (tall-tale, deep-dive, ...): the hook badge for the
first 2.5 s, the corner watermark, and the animated end card (profile picture, handle, Subscribe). Sound is untouched.

    python3 brand_end.py <in.mp4> <out.mp4> <project folder>     (the project's brand/ and fonts/, from new_video.sh)
"""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ak_build', HERE.parent / 'styles/ai-animation/example/tools/build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def main(src, out, project):
    P = Path(project)
    B = build.load_brand(P)
    if not B:
        sys.exit(f'no brand/brand.yaml in {P}: start the project with new_video.sh')
    dur = float(
        subprocess.run(
            [
                'ffprobe',
                '-v',
                'error',
                '-select_streams',
                'v:0',
                '-show_entries',
                'stream=duration',
                '-of',
                'csv=p=0',
                src,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        .stdout.strip()
        .strip(',')
    )
    tmp = Path(tempfile.mkdtemp(prefix='brand-'))
    ass = tmp / 'brand.ass'
    bare = tmp / 'bare'
    bare.mkdir()
    (bare / 'fonts').symlink_to((P / 'fonts').resolve())
    build.write_ass(bare, {'lines': []}, [], dur, ass, B)  # a folder without words: the style drew its own captions
    extra, steps = build.brand_overlays(B, dur, 1, tmp)
    chain, last = [f"[0:v]ass='{ass}':fontsdir='{(P / 'fonts').resolve()}':shaping=complex[c0]"], '[c0]'
    for k, (prep, ov, lab) in enumerate(steps):
        chain += [prep, f'{last}{lab}{ov}[o{k}]']
        last = f'[o{k}]'
    build.run(
        [
            'ffmpeg',
            '-v',
            'error',
            '-y',
            '-i',
            src,
            *extra,
            '-filter_complex',
            ';'.join(chain + [f'{last}format=yuv420p[v]']),
            '-map',
            '[v]',
            '-map',
            '0:a',
            '-t',
            f'{dur:.3f}',
            '-c:v',
            'libx264',
            '-preset',
            'veryfast',
            '-crf',
            '18',
            '-c:a',
            'copy',
            '-movflags',
            '+faststart',
            str(out),
        ]
    )
    print(f'{out}: branded ({dur:.2f} s)')


if __name__ == '__main__':
    main(*sys.argv[1:4])
