"""Lab face: progress layers (line / arc) on the "ratio of time" codes, and a tap-started animation.

  rows 150, 151, 153, 154  a progress bar (LineRes, draw type 6) on that code, over a grey track;
                           read how full each is against the clock to learn what each code measures
  ring                     an arc (ArcRes, draw type 7) on code 151, 0-360 degrees
  HIT                      an animation with click_start = 1, play once: tap the face, a square grows

Usage: python3 -I lab_progress.py [out_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import W, H, glyph, word  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

TITLE = 'Lab Progress'
CODES = [150, 151, 153, 154]
WHITE, GREY, YEL = (240, 240, 240), (120, 120, 130), (248, 216, 72)
BAR_X, BAR_W, BAR_H = 96, 170, 16
RING_C, RING_R, RING_W = (200, 380), 44, 12


def build(font_dir, out_dir, previews=None):
    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)
    clock = [add(glyph(str(i), 3, WHITE, None, cell=6)) for i in range(10)]
    n_colon = add(glyph(':', 3, WHITE, None, cell=4))
    labels = [add(word(str(c), 3, GREY)) for c in CODES]
    n_tap = add(word('HIT', 3, GREY))
    n_track = add(Image.new('RGBA', (BAR_W, BAR_H), (50, 50, 60, 255)))
    n_bar = add(Image.new('RGBA', (BAR_W, BAR_H), YEL + (255,)))
    ring = Image.new('RGBA', (2 * RING_R + 1, 2 * RING_R + 1), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, 2 * RING_R, 2 * RING_R), outline=(96, 208, 240, 255), width=RING_W)
    track = Image.new('RGBA', ring.size, (0, 0, 0, 0))
    ImageDraw.Draw(track).ellipse((0, 0, 2 * RING_R, 2 * RING_R), outline=(50, 50, 60, 255), width=RING_W)
    n_ring_track, n_ring = add(track), add(ring)
    taps = []
    for f in range(6):
        im = Image.new('RGBA', (60, 60), (0, 0, 0, 0))
        r = 4 + 5 * f
        ImageDraw.Draw(im).rectangle((30 - r, 30 - r, 30 + r, 30 + r), outline=(240, 120, 160, 255), width=3)
        taps.append(add(im))

    def img(i, name, x, y):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, 0)])])

    def lst(i, names, x, y, src):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])])

    def rect(x, y, w, h):
        return [(1, x), (2, y), (3, w), (4, h)]

    def line(i, name, x, y, w, h, code):
        return (5, [(1, i), (2, 6), (9, [(1, name), (2, rect(x, y, w, h)), (3, code), (8, 0)])])

    def arc(i, name, code):
        cx, cy = RING_C
        return (5, [(1, i), (2, 7), (10, [(1, name), (2, rect(cx - RING_R, cy - RING_R, 2 * RING_R + 1, 2 * RING_R + 1)),
                                          (3, [(1, cx), (2, cy)]), (4, RING_R), (5, RING_W), (6, 0), (7, 360),
                                          (8, code)])])

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0)]
    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    cw, x0, y0 = 18, 96, 24
    for src, n, x in ((59, 3, x0), (60, 10, x0 + cw), (61, 6, x0 + 2 * cw + 12), (62, 10, x0 + 3 * cw + 12)):
        t.append(lst(k, clock[:n], x, y0, src)); k += 1
    t.append(img(k, n_colon, x0 + 2 * cw, y0)); k += 1
    for r, code in enumerate(CODES):
        y = 90 + r * 50
        t.append(img(k, labels[r], 20, y)); k += 1
        t.append(img(k, n_track, BAR_X, y)); k += 1
        t.append(line(k, n_bar, BAR_X, y, BAR_W, BAR_H, code)); k += 1
    t.append(img(k, n_ring_track, RING_C[0] - RING_R, RING_C[1] - RING_R)); k += 1
    t.append(arc(k, n_ring, 151)); k += 1
    t.append(img(k, n_tap, 20, 370)); k += 1
    ordered = [*[(1, n) for n in taps], (2, [(1, 30), (2, 400)]), (3, 120), (4, 100), (5, 0), (6, 1), (7, 0), (8, 0)]
    unused = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
    t.append((9, [(1, k), (2, 11), (3, ordered), (4, unused)]))

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    build_stack.two_pass(build, None, sys.argv[1] if len(sys.argv) > 1 else 'build/lab_progress', TITLE)
