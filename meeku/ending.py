"""The three buttons at the end of every video: follow, share, subscribe, in English in Times Roman (the owner's wish of 2026-12-27)."""

from pathlib import Path

NAMES, GAP = ('end-follow.png', 'end-share.png', 'end-subscribe.png'), 12
SIZE = 0.8  # small, so that the face stays the main thing (the owner's wish of 2026-12-27)
WIDTHS = tuple(round(w * SIZE) for w in (232, 219, 295))
WIDTH = sum(WIDTHS) + 2 * GAP


def buttons(folder, source, target, start, x, y):
    """an ffmpeg graph from the picture `source` to `target`: one button after the other drops in from `start` (seconds) and stays"""
    graph, now = '', source
    for i, (name, width) in enumerate(zip(NAMES, WIDTHS)):
        t = round(start + 0.45 * i, 2)
        drop = f'{y}-if(lt(t-{t},0.6),70*exp(-7*(t-{t}))*cos(13*(t-{t})),0)'
        new = target if i == 2 else f'{target}{i}'
        graph += f"movie={Path(folder) / name},format=rgba,scale={width}:-1:flags=lanczos[{target}b{i}];[{now}][{target}b{i}]overlay={x}:'{drop}':enable='gte(t,{t})'[{new}];"
        x, now = x + width + GAP, new
    return graph
