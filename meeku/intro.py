"""What stands before a long video: the notice about jump scares. There is no logo intro (the owner's wish of 2027-01-01)."""

import subprocess as sp
from pathlib import Path

FPS = 30
ENCODE = '-c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart'.split()
CSV = ['-of', 'csv=p=0']


def seconds(clip):
    return round(
        float(sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', *CSV, str(clip)]))
    )


def before(video, clips):
    """puts whole clips (the notice) before a long video. Returns how many seconds longer it is"""
    video, new = Path(video), Path(video).with_suffix('.intro.mp4')
    files = [*clips, video]
    graph = ''
    for i, f in enumerate(files):
        end = f',trim=duration={seconds(f)}' if i < len(clips) else ''
        graph += f'[{i}:v]fps={FPS},format=yuv420p,setsar=1{end},setpts=PTS-STARTPTS[v{i}];'
        end = f',apad,atrim=duration={seconds(f)}' if i < len(clips) else ''
        graph += f'[{i}:a]aresample=44100,aformat=channel_layouts=mono{end},asetpts=PTS-STARTPTS[a{i}];'
    graph += ''.join(f'[v{i}][a{i}]' for i in range(len(files))) + f'concat=n={len(files)}:a=1[v][a]'
    inputs = [x for f in files for x in ('-i', str(f))]
    cmd = ['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', graph, '-map', '[v]', '-map', '[a]']
    sp.run([*cmd, *ENCODE, str(new)], check=True)
    new.replace(video)
    return sum(map(seconds, clips))
