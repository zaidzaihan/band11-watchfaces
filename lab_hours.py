"""Lab face: which value code gives the 24-hour hour, whatever the band's 12/24 h setting?

Rows "CODE  nn": each is a 24-entry list keyed on CODE whose entry i shows the number i (00-23).
At 12:xx AM a 24-hour code shows 00; a 12-hour one shows 12 (or nothing / something else).
Codes: 99 (Theme Studio "Hours of time"), 12 and 233 (in the "Num of time" type), 119 for reference.

Usage: python3 -I lab_hours.py [out_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import W, H, glyph, word  # noqa: E402
from PIL import Image  # noqa: E402

TITLE = 'Lab Hours'
ROWS = [99, 12, 233, 119]
WHITE, GREY, YEL = (240, 240, 240), (120, 120, 130), (248, 216, 72)


def num(n, scale, color):
    a, b = glyph(str(n // 10), scale, color, None, cell=6), glyph(str(n % 10), scale, color, None, cell=6)
    im = Image.new('RGBA', (a.width + b.width, a.height), (0, 0, 0, 0))
    im.alpha_composite(a, (0, 0)); im.alpha_composite(b, (a.width, 0))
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
    nums = [add(num(i, 4, YEL)) for i in range(24)]
    labels = [add(word(str(c), 4, GREY)) for c in ROWS]

    def img(i, name, x, y):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, 0)])])

    def lst(i, names, x, y, src):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])])

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0)]
    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    cw, x0, y0 = 24, 70, 40
    for src, n, x in ((59, 3, x0), (60, 10, x0 + cw), (61, 6, x0 + 2 * cw + 16), (62, 10, x0 + 3 * cw + 16)):
        t.append(lst(k, clock[:n], x, y0, src)); k += 1
    t.append(img(k, n_colon, x0 + 2 * cw, y0)); k += 1
    for r, code in enumerate(ROWS):
        y = 130 + r * 70
        t.append(img(k, labels[r], 40, y)); k += 1
        t.append(lst(k, nums, 170, y, code)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    build_stack.two_pass(build, None, sys.argv[1] if len(sys.argv) > 1 else 'build/lab_hours', TITLE)
