"""Render a .hwt the way the band would at a given time (lists, single images, line/arc progress, AOD).
Approximate: arcs and lines are drawn by clipping their image; animations are not drawn.

python3 -I render_face.py FACE.hwt OUT.png HH:MM [weekday 1-7] [--aod] [--hour99]
"""
import math
import sys
import tempfile

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import check_face  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def values(h, m, wd, day=16, hour99=False):
    h12 = (h - 1) % 12 + 1
    return {59: h12 // 10, 60: h12 % 10, 61: m // 10, 62: m % 10, 50: int(h >= 12), 52: wd,
            99: h if hour99 else ((h + 1) % 24) // 2, 70: day // 10, 71: day % 10,
            153: m / 60, 151: (h + m / 60) / 24, 116: 1, 53: 1}


def render(path, h, m, wd=3, aod=False, hour99=False):
    b = check_face.face_bin(path)
    with tempfile.NamedTemporaryFile() as t:
        t.write(b); t.flush()
        _, lay, recs = hwface.read(t.name)
    imgs = {}

    def im(name):
        if name not in imgs:
            w, hh, px = hwface.decode(recs[int(name) - 1])
            imgs[name] = hwface.to_pil(w, hh, px).convert('RGBA')
        return imgs[name]
    v = values(h, m, wd, hour99=hour99)
    out = Image.new('RGBA', (286, 482), (0, 0, 0, 255))
    for el in pb.getall(pb.dec(lay), 1):
        for layer in pb.getall(el, 5):
            kind = pb.get(layer, 2)
            if kind == 1:
                d = pb.get(layer, 4); amb = pb.get(d, 5, 0)
                if (amb == 1) != aod and amb != 2: continue
                p = pb.get(d, 2); out.alpha_composite(im(pb.get(d, 1)), (pb.get(p, 1, 0), pb.get(p, 2, 0)))
            elif kind == 2:
                d = pb.get(layer, 5); amb = pb.get(d, 6, 0)
                if (amb == 1) != aod and amb != 2: continue
                names = pb.getall(d, 1); val = v.get(pb.get(d, 3), 0)
                if 0 <= val < len(names):
                    p = pb.get(d, 2); out.alpha_composite(im(names[val]), (pb.get(p, 1, 0), pb.get(p, 2, 0)))
            elif kind in (6, 7) and not aod:
                d = pb.get(layer, 9 if kind == 6 else 10)
                r = pb.get(d, 2); x, y, w, hh = (pb.get(r, i, 0) for i in (1, 2, 3, 4))
                ratio = v.get(pb.get(d, 3 if kind == 6 else 8), 0)
                src = im(pb.get(d, 1))
                if kind == 6:
                    cut = src.crop((0, 0, max(1, round(w * ratio)), hh))
                    out.alpha_composite(cut, (x, y))
                else:
                    mask = Image.new('L', src.size, 0)
                    ImageDraw.Draw(mask).pieslice((0, 0, src.width - 1, src.height - 1), -90, -90 + 360 * ratio, fill=255)
                    part = Image.new('RGBA', src.size, (0, 0, 0, 0)); part.paste(src, (0, 0), mask)
                    out.alpha_composite(part, (x, y))
    return out


if __name__ == '__main__':
    hh, mm = map(int, sys.argv[3].split(':'))
    pos = [a for a in sys.argv[4:] if not a.startswith('--')]
    render(sys.argv[1], hh, mm, int(pos[0]) if pos else 3, '--aod' in sys.argv, '--hour99' in sys.argv).save(sys.argv[2])
