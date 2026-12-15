"""Lab face: does the band play value-switched animations (AnimatedLayer draw type 12, SelectedOrderedRes)?

Rows (each frame = the set's digit + a dot that moves while it animates):
  ANIM  plain animation (draw type 11), known to work on the Band 11: the dot must move
  TIME  draw type 12 on code 64 (seconds ones, officially allowed): digit should count 0-9, dot moving
  WTHR  draw type 12 on code 53 (weather, not officially allowed): digit = weather type, dot moving?
  CLOCK plain time digits, to show the face is live

Usage: python3 -I lab_anim.py [out_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import W, H, glyph, word  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

TITLE = 'Lab Anim'
WHITE, GREY, YEL, CYAN = (240, 240, 240), (120, 120, 130), (248, 216, 72), (96, 208, 240)
NF = 4                                  # frames per set (max 5)
FW, FH = 120, 24


def frame(digit, f, color):
    im = Image.new('RGBA', (FW, FH), (0, 0, 0, 255))
    if digit is not None:
        g = glyph(str(digit), 3, color, None, cell=6)
        im.alpha_composite(g, (0, 0))
    x = 36 + f * 20
    ImageDraw.Draw(im).rectangle((x, 6, x + 11, 17), fill=color + (255,))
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

    clock = [add(glyph(str(i), 4, WHITE, None, cell=6)) for i in range(10)]
    n_colon = add(glyph(':', 4, WHITE, None, cell=4))
    labels = {k: add(word(k, 3, GREY)) for k in ('ANIM', 'TIME', 'WTHR')}
    ctrl = [add(frame(None, f, WHITE)) for f in range(NF)]
    sets_sec = [[add(frame(d, f, YEL)) for f in range(NF)] for d in range(10)]
    sets_wx = [[add(frame(d, f, CYAN)) for f in range(NF)] for d in range(10)]

    def img(i, name, x, y):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, 0)])])

    def lst(i, names, x, y, src):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])])

    def ordered(i, names, x, y, interval):
        o = [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, interval), (4, 100), (5, 1), (6, 0), (7, 0), (8, 0)]
        u = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
        return (9, [(1, i), (2, 11), (3, o), (4, u)])

    def selected(i, sets, x, y, interval, code):
        sel = [(s + 1, n) for s in range(10) for n in sets[s]]
        sel += [(11, [(1, x), (2, y)]), (12, interval), (13, code), (14, 1), (15, 0), (16, 0), (17, 0)]
        u = [(2, [(1, 0), (2, 0)]), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0)]
        return (9, [(1, i), (2, 12), (3, u), (4, sel)])

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0)]
    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    cw = 24
    x0, y0 = 70, 40
    for src, n, x in ((59, 3, x0), (60, 10, x0 + cw), (61, 6, x0 + 2 * cw + 16), (62, 10, x0 + 3 * cw + 16)):
        t.append(lst(k, clock[:n], x, y0, src)); k += 1
    t.append(img(k, n_colon, x0 + 2 * cw, y0)); k += 1
    rows = (('ANIM', 140), ('TIME', 220), ('WTHR', 300))
    for name, y in rows:
        t.append(img(k, labels[name], 20, y)); k += 1
    t.append(ordered(k, ctrl, 130, 140, 250)); k += 1
    t.append(selected(k, sets_sec, 130, 220, 250, 64)); k += 1
    t.append(selected(k, sets_wx, 130, 300, 250, 53)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    build_stack.two_pass(build, None, sys.argv[1] if len(sys.argv) > 1 else 'build/lab_anim', TITLE)
