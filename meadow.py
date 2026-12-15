"""Pixel-art "open air" watch face: banded sky with drifting clouds, birds, hills, a meadow with swaying
grass and a sparkling pond, and the time in a handheld-RPG style dialogue box. All art is original and
drawn procedurally at half resolution (143x241), then scaled 2x with nearest neighbour.

Animations use Element.animatedlayers (field 9, AnimatedLayer / OrderedRes per template_watch2.proto).

Usage: python3 -I meadow.py [out_dir]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

W, H = 286, 482
LW, LH = 143, 241                 # low-res canvas, scaled 2x
TITLE = 'Meadow'

C = dict(
    sky0=(112, 176, 248), sky1=(136, 192, 248), sky2=(160, 208, 248), sky3=(184, 224, 248),
    cloud=(248, 248, 248), cloud_sh=(208, 224, 240),
    hill_far=(120, 176, 200), hill_far2=(104, 160, 184),
    hill=(88, 168, 96), hill_dk=(64, 136, 80),
    tree=(48, 112, 64), tree_dk=(32, 80, 48),
    grass=(120, 200, 88), grass2=(104, 184, 72), grass_dk=(72, 152, 64), tuft=(56, 136, 56),
    path=(232, 216, 160), path_dk=(208, 184, 128),
    water=(88, 152, 240), water_lt=(136, 192, 248), water_dk=(64, 120, 208),
    sparkle=(255, 255, 255),
    flower_r=(232, 80, 72), flower_y=(248, 216, 72), flower_w=(248, 248, 240),
    bird=(56, 64, 88),
    box=(248, 248, 248), box_line=(72, 80, 96), box_line2=(152, 168, 184), text=(72, 72, 80), text_sh=(200, 200, 208),
)
T = (0, 0, 0, 0)


def rgba(c, a=255):
    return c + (a,)


def up(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


# ---------------------------------------------------------------- pixel font (original 5x7)
FONT = {
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    ':': ["000", "010", "010", "000", "010", "010", "000"],
}


def glyph(ch, scale, color, shadow=None, cell=None):
    """One character as an RGBA image in screen pixels: each font pixel = scale x scale, with a
    one-font-pixel drop shadow to the right and below (handheld RPG text style)."""
    rows = FONT[ch]
    gw, gh = len(rows[0]), len(rows)
    cw = cell if cell is not None else gw + 1
    im = Image.new('RGBA', (cw * scale, (gh + 1) * scale), T)
    d = ImageDraw.Draw(im)
    for layer, (dx, col) in enumerate(((1, shadow), (0, color))):
        if col is None:
            continue
        for y, row in enumerate(rows):
            for x, bit in enumerate(row):
                if bit == '1':
                    px, py = (x + dx) * scale, (y + dx) * scale
                    d.rectangle((px, py, px + scale - 1, py + scale - 1), fill=rgba(col))
    return im


def word(text, scale, color, shadow=None):
    ims = [glyph(ch, scale, color, shadow) for ch in text]
    out = Image.new('RGBA', (sum(i.width for i in ims), ims[0].height), T)
    x = 0
    for i in ims:
        out.alpha_composite(i, (x, 0))
        x += i.width
    return out


# ---------------------------------------------------------------- scene (low-res)
def cloud_shape(d, x, y, w, rnd):
    """A puffy pixel cloud: flat base with three lumps on top, the middle one biggest; light shadow under."""
    base_h = max(3, w // 7)
    by = y + w // 3                                        # top of the flat base
    lumps = [(x + w * 0.24, max(3, round(w * 0.17))), (x + w * 0.52, max(4, round(w * 0.25))),
             (x + w * 0.78, max(3, round(w * 0.15)))]
    for cx, r in lumps:                                    # shadow pass, 1 px lower
        d.ellipse((cx - r, by - r + 2, cx + r, by + r + 2), fill=rgba(C['cloud_sh']))
    d.rounded_rectangle((x, by + 1, x + w, by + base_h + 1), radius=2, fill=rgba(C['cloud_sh']))
    for cx, r in lumps:
        d.ellipse((cx - r, by - r, cx + r, by + r), fill=rgba(C['cloud']))
    d.rounded_rectangle((x, by, x + w, by + base_h - 1), radius=2, fill=rgba(C['cloud']))


def cloud_band(period, height, seed):
    """A horizontally periodic strip of clouds, `period` px wide (tiled to make a seamless loop)."""
    rnd = random.Random(seed)
    tile = Image.new('RGBA', (period * 3, height), T)
    d = ImageDraw.Draw(tile)
    specs = [(4, 2, 30), (44, 12, 22), (72, 0, 18)]
    for x, y, w in specs:
        for k in range(3):
            cloud_shape(d, x + k * period, y, w, random.Random(seed + x))
    return tile.crop((period, 0, period * 2, height))   # the middle tile includes overlaps from neighbours


def scene():
    im = Image.new('RGBA', (LW, LH), rgba(C['sky0']))
    d = ImageDraw.Draw(im)
    # sky bands with a dithered seam between them (GBA-style gradient)
    bands = [(0, C['sky0']), (40, C['sky1']), (66, C['sky2']), (84, C['sky3'])]
    for i, (y, col) in enumerate(bands):
        d.rectangle((0, y, LW, 110), fill=rgba(col))
        if i:
            prev = bands[i - 1][1]
            for x in range(0, LW, 2):
                d.point((x + (y % 2), y), fill=rgba(prev))
    # far mountains
    rnd = random.Random(3)
    for x in range(LW):
        top = 92 + int(6 * math.sin(x / 13.0) + 4 * math.sin(x / 5.3 + 1))
        d.line((x, top, x, 112), fill=rgba(C['hill_far'] if (x // 3) % 5 else C['hill_far2']))
    # near hills
    for x in range(LW):
        top = 104 + int(5 * math.sin(x / 19.0 + 2) + 2 * math.sin(x / 7.0))
        d.line((x, top, x, 124), fill=rgba(C['hill']))
        d.point((x, top), fill=rgba(C['hill_dk']))
    # tree line: round pixel trees
    x = -2
    while x < LW + 4:
        r = rnd.randint(4, 6)
        y = 116 - r + rnd.randint(-1, 1)
        d.ellipse((x - r, y - r, x + r, y + r), fill=rgba(C['tree_dk']))
        d.ellipse((x - r + 1, y - r, x + r - 1, y + r - 2), fill=rgba(C['tree']))
        x += r + rnd.randint(3, 6)
    # meadow
    d.rectangle((0, 120, LW, LH), fill=rgba(C['grass']))
    for y in range(120, LH):
        for x in range((y * 7) % 9, LW, 9):
            if rnd.random() < 0.6:
                d.point((x, y), fill=rgba(C['grass2']))
    # winding dirt path from the bottom up into the hills
    for y in range(124, LH):
        t = (y - 124) / (LH - 124)
        cx = 92 - 40 * t + 8 * math.sin(y / 14.0)
        hw = 2 + 16 * t
        d.line((cx - hw, y, cx + hw, y), fill=rgba(C['path']))
        d.point((cx - hw, y), fill=rgba(C['path_dk']))
        d.point((cx + hw, y), fill=rgba(C['path_dk']))
    # pond on the right
    d.ellipse((92, 140, 136, 160), fill=rgba(C['water_dk']))
    d.ellipse((93, 141, 135, 158), fill=rgba(C['water']))
    d.line((100, 145, 112, 145), fill=rgba(C['water_lt']))
    d.line((116, 150, 126, 150), fill=rgba(C['water_lt']))
    # flowers
    for _ in range(40):
        fx, fy = rnd.randint(2, LW - 3), rnd.randint(128, 186)
        if im.getpixel((fx, fy))[:3] not in (C['grass'], C['grass2']):
            continue
        col = rnd.choice((C['flower_r'], C['flower_y'], C['flower_w']))
        d.point((fx, fy), fill=rgba(col))
        d.point((fx, fy + 1), fill=rgba(C['grass_dk']))
    return im


TUFTS = [(8, 176), (24, 168), (40, 182), (62, 172), (78, 184), (128, 172), (112, 180), (136, 186), (16, 186)]


def tufts_frame(lean):
    """Tall grass tufts leaning by `lean` px at the tip (drawn over the meadow)."""
    im = Image.new('RGBA', (LW, LH), T)
    d = ImageDraw.Draw(im)
    for x, y in TUFTS:
        for bx, h in ((-2, 6), (0, 8), (2, 6)):
            d.line((x + bx, y, x + bx + lean, y - h), fill=rgba(C['tuft']))
            d.point((x + bx + lean, y - h), fill=rgba(C['grass_dk']))
    return im


def dialog_box():
    """Rounded double-border text box at the bottom (low-res coordinates)."""
    x0, y0, x1, y1 = 6, 190, LW - 7, 232
    im = Image.new('RGBA', (LW, LH), T)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), radius=4, fill=rgba(C['box_line']))
    d.rounded_rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), radius=3, fill=rgba(C['box_line2']))
    d.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y1 - 2), radius=3, fill=rgba(C['box']))
    return im, (x0, y0, x1, y1)


def crop_up(im):
    """Scale 2x and crop to content; returns (image, (x, y)) in screen px."""
    big = up(im)
    bb = big.getbbox()
    return big.crop(bb), bb[:2]


# ---------------------------------------------------------------- build
def build(font_dir, out_dir, previews=None):
    base = scene()                                 # grass tufts come from the animation
    box, (bx0, by0, bx1, by1) = dialog_box()
    base.alpha_composite(box)
    base_big = up(base)

    # ---- animation frames (screen px), each as (frames, position, interval ms) ----
    anims = []
    # clouds: a 96 px periodic band drifting 2 px (low-res) per frame -> 48 frames = one full period
    period, band_h = 96, 30
    band = cloud_band(period, band_h, seed=7)
    tiles = (LW + period) // period + 2
    strip = Image.new('RGBA', (tiles * period, band_h), T)
    for k in range(tiles):
        strip.alpha_composite(band, (k * period, 0))
    # offset 2f px: after 48 frames the strip has moved exactly one period, so the loop is seamless
    cloud_frames = [up(strip.crop((2 * f, 0, 2 * f + LW, band_h))) for f in range(48)]
    anims.append((cloud_frames, (0, 2 * 14), 420))

    # birds: two small birds crossing in 30 frames, then 18 empty frames (a pause)
    bird_h = 24
    bird_frames = []
    for f in range(48):
        fr = Image.new('RGBA', (LW, bird_h), T)
        d = ImageDraw.Draw(fr)
        if f < 30:
            for i, (dx, dy) in enumerate(((0, 0), (-9, 5))):
                x = -12 + f * 5.5 + dx
                y = 8 + dy + round(2 * math.sin(f / 3.0 + i))
                up_ = (f + i) % 4 < 2
                if up_:
                    d.line((x - 3, y - 2, x, y), fill=rgba(C['bird']))
                    d.line((x, y, x + 3, y - 2), fill=rgba(C['bird']))
                else:
                    d.line((x - 3, y + 1, x, y), fill=rgba(C['bird']))
                    d.line((x, y, x + 3, y + 1), fill=rgba(C['bird']))
        bird_frames.append(up(fr))
    anims.append((bird_frames, (0, 2 * 46), 140))

    # grass tufts swaying: 0, 1, 2, 1, 0, -1, -2, -1
    # wind blows left (the clouds drift left): tufts lean left and only flex a little with gusts
    sway = [-1, -1, -1, -2, -2, -2, -1, -1]
    tf = [tufts_frame(l) for l in sway]
    ty0, ty1 = 158, 190
    anims.append(([up(t.crop((0, ty0, LW, ty1))) for t in tf], (0, 2 * ty0), 260))

    # pond sparkles
    sp = []
    spots = [(104, 147), (121, 152), (110, 155), (128, 146)]
    for f in range(8):
        fr = Image.new('RGBA', (48, 22), T)
        d = ImageDraw.Draw(fr)
        sx, sy = spots[f % len(spots)]
        sx, sy = sx - 90, sy - 139
        if f % 2 == 0:
            d.point((sx, sy), fill=rgba(C['sparkle']))
            for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                d.point((sx + ox, sy + oy), fill=rgba(C['water_lt']))
        sp.append(up(fr))
    anims.append((sp, (2 * 90, 2 * 139), 300))

    # blinking "next" arrow in the dialog box
    arrow = Image.new('RGBA', (7, 5), T)
    ImageDraw.Draw(arrow).polygon(((0, 0), (6, 0), (3, 3)), fill=rgba(C['box_line']))
    blank = Image.new('RGBA', (7, 5), T)
    anims.append(([up(arrow), up(blank)], (2 * (bx1 - 12), 2 * (by1 - 9)), 500))

    # ---- clock + date in the dialog box (font pixel = 3 screen px for time, 2 for date) ----
    S, SD = 4, 2
    dig = [glyph(str(i), S, C['text'], C['text_sh'], cell=6) for i in range(10)]
    colon = glyph(':', S, C['text'], C['text_sh'], cell=4)
    cw = dig[0].width
    time_w = 4 * cw + colon.width
    tx = (W - time_w) // 2 + 14
    ty = 2 * by0 + 22
    xs = [tx, tx + cw, tx + 2 * cw + colon.width, tx + 3 * cw + colon.width]
    days = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    wd = [word(w, SD, C['text'], C['text_sh']) for w in days]
    ddig = [glyph(str(i), SD, C['text'], C['text_sh'], cell=6) for i in range(10)]
    dx = 2 * bx0 + 14
    dy = 2 * by0 + 12

    # AOD: no scene, just the time in dim pixels
    dim = (120, 128, 140)
    dig_aod = [glyph(str(i), S, dim, None, cell=6) for i in range(10)]
    colon_aod = glyph(':', S, dim, None, cell=4)

    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank_prev = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank_prev.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank_prev)
    n_base = add(base_big)
    anim_names = [([add(f) for f in frames], pos, iv) for frames, pos, iv in anims]
    dn = [add(i) for i in dig]
    n_colon = add(colon)
    wdn = [add(i) for i in wd]
    ddn = [add(i) for i in ddig]
    dn_aod = [add(i) for i in dig_aod]
    n_colon_aod = add(colon_aod)

    def img(i, name, x, y, aod):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod)])])

    def lst(i, names, x, y, src, aod):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod)])])

    def animated(idx, names, pos, interval):
        ordered = [*[(1, n) for n in names], (2, [(1, pos[0]), (2, pos[1])]),
                   (3, interval), (4, 100), (5, 1), (6, 0), (7, 0), (8, 0)]
        unused = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
        return (9, [(1, idx), (2, 11), (3, ordered), (4, unused)])

    bg = [(1, 0), (2, 0), (4, n_prev),
          img(0, n_black, 0, 0, 0),
          img(1, n_base, 0, 0, 0)]
    for i, (names, pos, iv) in enumerate(anim_names):
        bg.append(animated(2 + i, names, pos, iv))

    t = [(1, 1), (2, 0), (4, b'')]
    k = 0
    for aod, names, cn in ((0, dn, n_colon), (1, dn_aod, n_colon_aod)):
        for src, n, x in ((59, 3, xs[0]), (60, 10, xs[1]), (61, 6, xs[2]), (62, 10, xs[3])):
            t.append(lst(k, names[:n], x, ty, src, aod)); k += 1
        t.append(img(k, cn, xs[1] + cw, ty, aod)); k += 1
    t.append(lst(k, wdn, dx, dy, 52, 0)); k += 1
    dday_x = dx + wd[1].width + 2 * SD
    t.append(lst(k, ddn[:4], dday_x, dy, 70, 0)); k += 1
    t.append(lst(k, ddn, dday_x + ddig[0].width, dy, 71, 0)); k += 1

    layout = pb.enc([(1, bg), (1, t), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    # animation preview (GIF) for checking on the laptop
    if previews is None:
        frames = []
        for f in range(48):
            fr = base_big.copy()
            for frames_, pos, _ in anims:
                fr.alpha_composite(frames_[f % len(frames_)], pos)
            frames.append(fr.convert('RGB'))
        frames[0].save(os.path.join(out_dir, 'preview.gif'), save_all=True, append_images=frames[1:],
                       duration=140, loop=0)
    return face


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'build/meadow'
    build_stack.two_pass(build, None, out, TITLE)
