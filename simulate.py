"""Draw a com.huawei.watchface from its layout with sample values, to check our reading of the format.

Usage: simulate.py <com.huawei.watchface> <out.png> [aod]
Number align: 0 = (x, y) is the top-left, 1 = (x, y) is the centre, 2 = x is the right edge, y the top.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwface  # noqa: E402
import pb  # noqa: E402
from PIL import Image  # noqa: E402

# sample values per data source code (what we believe each code means)
SAMPLE = {
    59: 1, 60: 4, 61: 3, 62: 5,      # 14:35
    63: 3, 64: 0,                    # seconds 30
    70: 2, 71: 8, 41: 1, 42: 1,      # 28/11
    52: 3,                           # weekday (Mon=1)
    54: 7,                           # battery 76% -> level 7 of 0..10
    9: 76, 12: 14, 13: 35, 3: 12, 15: 5, 26: 3, 238: 7,
    0: 8432, 1: 328, 2: 89, 18: 140, 19: 65,
    4: 24, 20: 40, 21: 20,
    68: 8,                           # step goal progress
}


def s32(v):
    return v - (1 << 32) if v >= 1 << 31 else v      # uint32-encoded negatives such as -1


def main(path, out, aod=False):
    ver, layout, recs = hwface.read(path)
    imgs = [hwface.to_pil(*hwface.decode(r)) for r in recs]

    def img(name):
        return imgs[int(name) - 1]

    canvas = Image.new('RGBA', (286, 482), (0, 0, 0, 255))
    tree = pb.dec(layout)
    unknown = set()

    def draw_elem(e, ox=0, oy=0, in_opt=False):
        """in_opt: element inside a slot option. The watch ignores field 2 there and places images by
        field 4 {x, y}, lists by field 5 {x, y} and numbers by their field 10 anchor (Stack Lab 3)."""
        kind = pb.get(e, 2)
        if kind == 1:                                  # static image
            d = pb.get(e, 4)
            if pb.get(d, 5, 0) != aod:
                return
            pos = pb.get(d, 4) if in_opt else pb.get(d, 2)
            canvas.alpha_composite(img(pb.get(d, 1)), (ox + s32(pb.get(pos, 1, 0)), oy + s32(pb.get(pos, 2, 0))))
        elif kind == 2:                                # image list indexed by value
            d = pb.get(e, 5)
            if pb.get(d, 6, 0) != aod:
                return
            names = pb.getall(d, 1)
            src = pb.get(d, 3)
            if src not in SAMPLE:
                unknown.add(src)
            v = min(SAMPLE.get(src, 0), len(names) - 1)
            pos = pb.get(d, 5) if in_opt else pb.get(d, 2)
            canvas.alpha_composite(img(names[v]), (ox + s32(pb.get(pos, 1, 0)), oy + s32(pb.get(pos, 2, 0))))
        elif kind == 3:                                # number from digit images
            d = pb.get(e, 6)
            if pb.get(d, 13, 0) != aod:
                return
            names = pb.getall(d, 1)
            src = pb.get(d, 5)
            if src not in SAMPLE:
                unknown.add(src)
            digits = [img(names[int(c)]) for c in str(SAMPLE.get(src, 0))]
            pitch = pb.get(d, 7, 0)     # field 7: fixed digit pitch in px, 0 = each image's width (Lab 1 + 2)
            steps = [pitch or i.width for i in digits[:-1]]
            total = sum(steps) + (digits[-1].width if digits else 0)
            pos = pb.get(d, 10) if in_opt else pb.get(d, 3)
            x, y = ox + pb.get(pos, 1, 0), oy + pb.get(pos, 2, 0)
            align = pb.get(d, 4, 0)
            x = x if align == 0 else x - total // 2 if align == 1 else x - total
            if align == 1:      # centred numbers: y is the vertical centre (confirmed on a Fit 3)
                y -= digits[0].height // 2 if digits else 0
            for di in digits:
                canvas.alpha_composite(di, (x, y))
                x += pitch or di.width
        # kind 5 (rotating hands) is skipped

    for layer in pb.getall(tree, 1):
        options = {pb.get(o, 1): pb.getall(o, 2) for o in pb.getall(layer, 7)}   # slot options by id
        for e in pb.getall(layer, 5):
            draw_elem(e)
        for w in pb.getall(layer, 8):
            for e in pb.getall(w, 6):
                draw_elem(e)
            if pb.get(w, 3) is not None:              # customisable slot: draw its default option
                box = pb.get(w, 5)
                for e in options.get(pb.get(w, 4), []):
                    draw_elem(e, pb.get(box, 1, 0), pb.get(box, 2, 0), in_opt=True)
    canvas.save(out)
    print('drawn', out, 'unknown sources (drawn as 0):', sorted(unknown))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
