"""Lab face 2: why does the weather-switched rain freeze on its first frame?

Every row is a SELECTED_ORDERED_RES animation on code 53 with the SAME frames in all 10 sets, so it plays
whatever the weather. Each row changes one thing from row 1 (the setup that animated in lab_anim.py):
  1  small 120x24, opaque,      250 ms   (baseline, known to work)
  2  small 120x24, opaque,      110 ms   (faster interval)
  3  small 120x24, transparent, 250 ms   (transparent pixels)
  4  big 286x120, transparent,  250 ms   (big frame)
  5  big 286x120, transparent,  110 ms   (big + fast, = the rain)
A square slides along each row while it animates.

Usage: python3 -I lab_anim_settings.py [out_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import W, H, glyph  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

TITLE = 'Lab Anim 2'
WHITE, GREY = (240, 240, 240), (120, 120, 130)
COLS = [(248, 216, 72), (96, 208, 240), (240, 120, 160), (120, 232, 120), (232, 160, 72)]
NF = 4


def frame(size, f, color, opaque):
    w, h = size
    im = Image.new('RGBA', size, (0, 0, 0, 255) if opaque else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 10 + f * (w - 40) // (NF - 1)
    d.rectangle((x, h // 2 - 8, x + 15, h // 2 + 7), fill=color + (255,))
    if h > 40:                                   # some rain-like streaks too
        for i in range(12):
            sx, sy = (i * 47 + f * 6) % w, (i * 29 + f * 12) % (h - 12)
            d.line((sx, sy, sx - 4, sy + 10), fill=(208, 222, 248, 200), width=2)
    return im


def build(font_dir, out_dir, previews=None):
    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)
    n_bgimg = add(Image.new('RGBA', (W, H), (24, 32, 56, 255)))      # a coloured bg so transparency shows
    clock = [add(glyph(str(i), 3, WHITE, None, cell=6)) for i in range(10)]
    n_colon = add(glyph(':', 3, WHITE, None, cell=4))
    nums = [add(glyph(str(i + 1), 3, GREY, None, cell=6)) for i in range(5)]

    rows = [((120, 24), True, 250, 70), ((120, 24), True, 110, 104), ((120, 24), False, 250, 138),
            ((286, 120), False, 250, 180), ((286, 120), False, 110, 330)]

    def img(i, name, x, y):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, 0)])])

    def lst(i, names, x, y, src):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])])

    def selected(i, frames, x, y, interval):
        sel = [(s + 1, n) for s in range(10) for n in frames]
        sel += [(11, [(1, x), (2, y)]), (12, interval), (13, 53), (14, 1), (15, 0), (16, 0), (17, 0)]
        u = [(2, [(1, 0), (2, 0)]), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0)]
        return (9, [(1, i), (2, 12), (3, u), (4, sel)])

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0), img(1, n_bgimg, 0, 0)]
    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    cw, x0, y0 = 18, 96, 20
    for src, n, x in ((59, 3, x0), (60, 10, x0 + cw), (61, 6, x0 + 2 * cw + 12), (62, 10, x0 + 3 * cw + 12)):
        t.append(lst(k, clock[:n], x, y0, src)); k += 1
    t.append(img(k, n_colon, x0 + 2 * cw, y0)); k += 1
    for r, (size, opaque, iv, y) in enumerate(rows):
        frames = [add(frame(size, f, COLS[r], opaque)) for f in range(NF)]
        big = size[0] == W
        t.append(img(k, nums[r], 4 if big else 20, y + (4 if big else 0))); k += 1
        t.append(selected(k, frames, 0 if big else 130, y, iv)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    build_stack.two_pass(build, None, sys.argv[1] if len(sys.argv) > 1 else 'build/lab_anim_settings', TITLE)
