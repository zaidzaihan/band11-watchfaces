"""Lab face: shows the raw index the band picks for several list value types, as a digit per row.

Each row is "CODE: d" where d is the list index (0-9) the band selected for that value type.
All rows live in the time element (lists there are known to work).

Usage: python3 -I lab_values.py [out_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import W, H, glyph, word  # noqa: E402
from PIL import Image  # noqa: E402

TITLE = 'Lab Values'
ROWS = [119, 50, 59, 60, 135, 136, 137, 138, 53, 116]
WHITE, GREY, YEL = (240, 240, 240), (120, 120, 130), (248, 216, 72)


def build(font_dir, out_dir, previews=None):
    S = 3
    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)

    digits = [add(glyph(str(i), S, YEL, None, cell=6)) for i in range(10)]
    clock = [add(glyph(str(i), 4, WHITE, None, cell=6)) for i in range(10)]
    n_colon = add(glyph(':', 4, WHITE, None, cell=4))
    labels = [add(word(f'{c}:', S, GREY)) for c in ROWS]

    def img(i, name, x, y):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, 0)])])

    def lst(i, names, x, y, src):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])])

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0)]
    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    cw = 6 * 4
    x0, y0 = 70, 34
    for src, n, x in ((59, 3, x0), (60, 10, x0 + cw), (61, 6, x0 + 2 * cw + 16), (62, 10, x0 + 3 * cw + 16)):
        t.append(lst(k, clock[:n], x, y0, src)); k += 1
    t.append(img(k, n_colon, x0 + 2 * cw, y0)); k += 1
    for r, code in enumerate(ROWS):
        y = 90 + r * 34
        t.append(img(k, labels[r], 40, y)); k += 1
        t.append(lst(k, digits, 160, y, code)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    build_stack.two_pass(build, None, sys.argv[1] if len(sys.argv) > 1 else 'build/lab_values', TITLE)
