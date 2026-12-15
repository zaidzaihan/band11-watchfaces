"""Depth-effect watch face (iOS lock screen style): photo, then a big clock, then the photo's subject on top,
so the clock looks like it sits behind the subject.

Clock layers and the subject cut-out live in the same element (time), the cut-out last, so draw order is
certain (the Donen face also mixes a static image into its time element).

Usage: python3 -I depth_astronaut.py PHOTO OUT_DIR [--crop x,y,w] [--clock-y Y]
  --crop  crop box in photo pixels: left, top, width (height follows the 286x482 screen ratio)
The subject is cut out by brightness against a dark background (works for space / night / studio shots).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

W, H = 286, 482
FONT = '/usr/share/fonts/noto/NotoSans-Black.ttf'
FONT_DATE = '/usr/share/fonts/noto/NotoSans-SemiBold.ttf'
CLOCK = (240, 244, 255, 255)
DATE = (220, 226, 240, 255)
DIM = 0.30                       # always-on brightness
WEEKDAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']   # code 52, index 1 = Monday
TITLE = 'Depth Astronaut'


def crop_photo(path, crop, pad_top=0):
    """Crop to the screen ratio. pad_top adds black above the photo first (more empty sky / space),
    which lets the subject sit lower and smaller."""
    src = Image.open(path).convert('RGB')
    im = Image.new('RGB', (src.width, src.height + pad_top), (0, 0, 0))
    im.paste(src, (0, pad_top))
    if crop:
        x, y, w = crop
    else:
        w = min(im.width, round(im.height * W / H))
        x, y = (im.width - w) // 2, 0
    h = round(w * H / W)
    return im.crop((x, y, x + w, y + h))


def cut_subject(region, seed, thresh=38, blue=28):
    """Alpha mask of the subject: bright, not sky/sea blue, and connected to `seed` (a point on the subject,
    screen px). Computed at 2x then scaled down for soft edges. Enclosed dark parts (a visor) are kept."""
    big = region.resize((W * 2, H * 2), Image.LANCZOS)
    a = np.asarray(big).astype(np.int16)
    lum = (a[..., 0] * 3 + a[..., 1] * 6 + a[..., 2]) // 10
    bluish = (a[..., 2] - a[..., 0]) > blue
    m = Image.fromarray(np.where((lum > thresh) & ~bluish, 255, 0).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    ImageDraw.floodfill(m, (seed[0] * 2, seed[1] * 2), 128)                   # keep the subject's component
    sub = np.where(np.asarray(m) == 128, 255, 0).astype(np.uint8)
    pad = Image.new('L', (W * 2 + 2, H * 2 + 2), 0)
    pad.paste(Image.fromarray(sub), (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)                                     # outside = border-connected
    mask = np.where(np.asarray(pad)[1:-1, 1:-1] == 128, 0, 255).astype(np.uint8)
    return Image.fromarray(mask).filter(ImageFilter.GaussianBlur(0.8)).resize((W, H), Image.LANCZOS)


def digit_set(size, stretch, color):
    """Digits 0-9 in one fixed cell, stretched vertically like the iOS 26 tall clock."""
    font = ImageFont.truetype(FONT, size)
    boxes = [font.getbbox(str(d), anchor='ls') for d in range(10)]
    top = min(b[1] for b in boxes)
    cw = max(b[2] - b[0] for b in boxes)
    h = -top + 1
    ims = []
    for d in range(10):
        b = boxes[d]
        im = Image.new('RGBA', (cw, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text(((cw - (b[2] - b[0])) / 2 - b[0], -top), str(d), font=font, fill=color, anchor='ls')
        ims.append(im.resize((cw, round(h * stretch)), Image.LANCZOS))
    colon = Image.new('RGBA', (round(size * 0.28), round(h * stretch)), (0, 0, 0, 0))
    r = max(3, round(size * 0.075))
    cx = colon.width // 2
    for cy in (colon.height * 0.33, colon.height * 0.72):
        ImageDraw.Draw(colon).ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    return ims, colon


def text_img(text, font, color):
    b = font.getbbox(text, anchor='ls')
    im = Image.new('RGBA', (b[2] - b[0] + 2, b[3] - b[1] + 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((-b[0] + 1, -b[1] + 1), text, font=font, fill=color, anchor='ls')
    return im


def dim(im):
    arr = np.asarray(im.convert('RGBA')).astype(np.float32)
    arr[..., :3] *= DIM
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')


def build(args, out_dir, previews=None):
    photo = crop_photo(args.photo, args.crop, args.pad_top).resize((W, H), Image.LANCZOS)
    size, stretch = args.size, args.stretch
    dg, colon = digit_set(size, stretch, CLOCK)
    dg_aod, colon_aod = digit_set(size, stretch, tuple(round(c * DIM) for c in CLOCK[:3]) + (255,))
    cell = dg[0].width
    gap = round(size * 0.04)
    clock_w = 4 * cell + 3 * gap + colon.width
    x0 = (W - clock_w) // 2
    y_clock = args.clock_y
    xs = [x0, x0 + cell + gap, x0 + 2 * cell + 2 * gap + colon.width, x0 + 3 * cell + 3 * gap + colon.width]
    x_colon = x0 + 2 * cell + gap + gap // 2
    clock_bottom = y_clock + dg[0].height

    alpha = cut_subject(photo, args.seed)
    subject = photo.convert('RGBA')
    subject.putalpha(alpha)
    bb = alpha.getbbox()
    subj, subj_pos = subject.crop(bb), bb[:2]
    subj_aod = dim(subj)

    # date row above the clock: weekday + day of month, centred for a 2-digit day
    fdate = ImageFont.truetype(FONT_DATE, 15)
    wd = [text_img(w, fdate, DATE) for w in WEEKDAYS]
    dd = [text_img(str(i), fdate, DATE) for i in range(10)]
    dcell = max(i.width for i in dd)
    wd_w = max(i.width for i in wd)
    date_w = wd_w + 6 + 2 * dcell
    xd = (W - date_w) // 2
    yd = y_clock - 24

    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))   # 001 picker thumbnail
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)
    n_photo = add(photo.convert('RGBA'))
    n_subj, n_subj_aod = add(subj), add(subj_aod)
    n_colon, n_colon_aod = add(colon), add(colon_aod)
    dnames = [add(i) for i in dg]
    dnames_aod = [add(i) for i in dg_aod]
    wdn = [add(i) for i in wd]
    ddn = [add(i) for i in dd]

    def img(i, name, x, y, aod):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod)])])

    def lst(i, names, x, y, src, aod):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod)])])

    bg = [(1, 0), (2, 0), (4, n_prev),
          img(0, n_black, 0, 0, 0),
          img(1, n_photo, 0, 0, 0)]

    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    # date (normal screen only)
    t.append(lst(k, wdn, xd, yd, 52, 0)); k += 1
    t.append(lst(k, ddn[:4], xd + wd_w + 6, yd, 70, 0)); k += 1
    t.append(lst(k, ddn, xd + wd_w + 6 + dcell, yd, 71, 0)); k += 1
    for aod, names, cn in ((0, dnames, n_colon), (1, dnames_aod, n_colon_aod)):
        for src, n, x in ((59, 3, xs[0]), (60, 10, xs[1]), (61, 6, xs[2]), (62, 10, xs[3])):
            t.append(lst(k, names[:n], x, y_clock, src, aod)); k += 1
        t.append(img(k, cn, x_colon, y_clock, aod)); k += 1
    # the subject last: drawn over the clock
    t.append(img(k, n_subj, *subj_pos, 0)); k += 1
    t.append(img(k, n_subj_aod, *subj_pos, 1)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('photo')
    ap.add_argument('out')
    ap.add_argument('--crop', type=lambda s: tuple(int(v) for v in s.split(',')))
    ap.add_argument('--clock-y', type=int, default=60)
    ap.add_argument('--pad-top', type=int, default=0)
    ap.add_argument('--seed', type=lambda s: tuple(int(v) for v in s.split(',')), required=True,
                    help='a point on the subject, in screen px')
    ap.add_argument('--size', type=int, default=92)
    ap.add_argument('--stretch', type=float, default=1.55)
    ap.add_argument('--title', default=TITLE)
    a = ap.parse_args()
    TITLE = a.title
    build_stack.two_pass(lambda f, o, previews=None: build(a, o, previews), None, a.out, TITLE)
