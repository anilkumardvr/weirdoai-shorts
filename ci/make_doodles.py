"""Draw the hand-drawn doodle icons in assets/doodles/icons/ (white wobbly strokes, navy outline, transparent).

Run once after changing the drawings: python ci/make_doodles.py   (needs: pip install cairocffi)
Each icon is a list of strokes; every stroke is a list of (x, y) points on a 0-100 grid, smoothed and given a slight
deterministic wobble so it looks drawn by hand.
"""
import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parent.parent / 'assets/doodles/icons'
S = 240                     # pixels
NAVY, WHITE = (7 / 255, 20 / 255, 38 / 255), (1, 1, 1)


def arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + 1)]


ICONS = {
    'question': [arc(50, 34, 18, 200, 400) + [(52, 52), (50, 64)], arc(50, 82, 3, 0, 360, 10)],
    'exclaim': [[(50, 14), (51, 40), (50, 64)], arc(50, 82, 3.5, 0, 360, 10)],
    'arrow': [[(14, 70), (30, 50), (52, 40), (78, 38)], [(64, 26), (80, 38), (66, 52)]],
    'arrow-down': [[(50, 12), (48, 40), (52, 78)], [(34, 62), (52, 80), (68, 62)]],
    'star': [[(50, 12), (60, 38), (88, 40), (66, 58), (74, 86), (50, 70), (26, 86), (34, 58), (12, 40), (40, 38), (50, 12)]],
    'sparkle': [[(50, 10), (54, 44), (90, 50), (54, 56), (50, 90), (46, 56), (10, 50), (46, 44), (50, 10)]],
    'heart': [[(50, 84), (16, 48)] + arc(32, 34, 17, 150, 330, 14)[1:] + arc(68, 34, 17, 210, 390, 14)[1:] + [(84, 48), (50, 84)]],
    'circle': [arc(50, 50, 36, -100, 260, 40)],
    'underline': [[(10, 60), (25, 54), (40, 62), (55, 54), (70, 62), (90, 55)]],
    'bulb': [arc(50, 40, 22, 140, 400, 30) + [(42, 68), (58, 68)], [(42, 76), (58, 76)], [(45, 84), (55, 84)],
             [(50, 8), (50, 2)], [(20, 18), (14, 12)], [(80, 18), (86, 12)]],
    'spiral': [[(50 + (2 + t * 1.2) * math.cos(t * 0.5), 50 + (2 + t * 1.2) * math.sin(t * 0.5)) for t in range(0, 30)]],
    'bubble': [arc(50, 44, 32, 110, 430, 40) + [(30, 86), (40, 72)]],
    'lines': [[(18, 22), (34, 36)], [(50, 10), (50, 30)], [(82, 22), (66, 36)]],      # "shine" marks around a word
}


def wobble(pts, k):
    out = []
    for i, (x, y) in enumerate(pts):
        j = math.sin(i * 1.7 + k * 2.3) * 0.9 + math.cos(i * 0.9 + k) * 0.6
        out.append((x + j, y - j * 0.7))
    return out


def path(ctx, pts):
    pts = [(x * S / 100, y * S / 100) for x, y in pts]
    ctx.move_to(*pts[0])
    for i in range(1, len(pts) - 1):                        # quadratic smoothing through midpoints
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        x0, y0 = ctx.get_current_point()
        cx, cy = pts[i]
        ctx.curve_to(x0 + 2 / 3 * (cx - x0), y0 + 2 / 3 * (cy - y0), mx + 2 / 3 * (cx - mx), my + 2 / 3 * (cy - my), mx, my)
    ctx.line_to(*pts[-1])


def draw(name, strokes):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); ctx = cairo.Context(surf)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for width, col in ((22, NAVY), (11, WHITE)):
        for k, st in enumerate(strokes):
            path(ctx, wobble(st, k)); ctx.set_source_rgb(*col); ctx.set_line_width(width); ctx.stroke()
    surf.write_to_png(str(OUT / f'{name}.png'))


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for n, st in ICONS.items(): draw(n, st)
    print(f'{len(ICONS)} icons -> {OUT}')
