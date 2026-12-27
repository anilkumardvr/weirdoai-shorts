"""The channel intro. Shorts: two seconds with the logo, right after the opening. Long videos: the drawn opening and the notice before them."""

import subprocess as sp
from pathlib import Path

SECONDS, FPS, MELT = 2, 30, 0.3
ENCODE = '-c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart'.split()
CSV = ['-of', 'csv=p=0']


def put(video, clip, frame):
    """puts the clip into the video before this frame. The pictures melt into each other, and its music fades out under the next line"""
    video, new = Path(video), Path(video).with_suffix('.intro.mp4')
    at = frame / FPS
    even = f'settb=1/{FPS},fps={FPS},format=yuv420p,setsar=1'
    hold = f'tpad=stop_mode=clone:stop_duration={MELT}'
    melt = f'xfade=transition=fade:duration={MELT}'
    graph = (
        f'[0:v]split[v1][v2];[v1]trim=end_frame={frame},setpts=PTS-STARTPTS,{even},{hold}[a];'
        f'[1:v]{even},trim=end_frame={SECONDS * FPS},{hold}[b];'
        f'[v2]trim=start_frame={frame},setpts=PTS-STARTPTS,{even}[c];'
        f'[a][b]{melt}:offset={at}[ab];[ab][c]{melt}:offset={at + SECONDS}[v];'
        '[0:a]aresample=44100,aformat=channel_layouts=mono,asplit[s1][s2];'
        f'[s1]atrim=end={at},afade=out:st={at - 0.25}:d=0.25,apad=whole_dur={at + SECONDS}[x];'
        f'[s2]atrim=start={at},asetpts=PTS-STARTPTS,afade=in:d=0.12[y];[x][y]concat=n=2:v=0:a=1[s];'
        f'[1:a]aresample=44100,aformat=channel_layouts=mono,adelay={round(at * 1000)}[n];'
        '[s][n]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[sound]'
    )
    files = ['-i', str(video), '-i', str(clip)]
    sp.run(
        ['ffmpeg', '-v', 'error', '-y', *files, '-filter_complex', graph, '-map', '[v]', '-map', '[sound]']
        + [*ENCODE, str(new)],
        check=True,
    )
    new.replace(video)


def seconds(clip):
    return round(
        float(sp.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', *CSV, str(clip)]))
    )


def before(video, clips):
    """puts whole clips (the channel opening, the notice) before a long video. Returns how many seconds longer it is"""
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
