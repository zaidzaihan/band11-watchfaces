"""Rainy Window: a countryside cottage window, design mockups (pixel art at 3x: 95 x 160 canvas).

python3 -I rainy_window.py  -> designs/rainy_window/mock_*.png and mockups.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw  # noqa: E402
from meadow import FONT  # noqa: E402

CW, CH, S = 95, 160, 3          # canvas and pixel scale (285 x 480 on a 286 x 482 screen)
T = (0, 0, 0, 0)

# --------------------------------------------------------------------------- palette (hand-picked)
P = {
    'ink': (36, 28, 32),
    # wood
    'w0': (58, 38, 34), 'w1': (92, 58, 44), 'w2': (128, 84, 56), 'w3': (166, 116, 74), 'w4': (196, 150, 98),
    # plaster wall
    'p0': (150, 128, 110), 'p1': (186, 164, 138), 'p2': (212, 192, 162), 'p3': (228, 212, 184),
    # gingham curtain
    'g0': (150, 52, 56), 'g1': (196, 82, 76), 'g2': (236, 216, 196), 'g3': (210, 168, 156),
    # cat
    'c0': (120, 64, 40), 'c1': (182, 102, 52), 'c2': (222, 142, 72), 'c3': (244, 186, 112),
    # pot / plant / mug
    't0': (128, 60, 40), 't1': (178, 92, 58), 't2': (212, 128, 82),
    'l0': (44, 84, 56), 'l1': (72, 124, 72), 'l2': (118, 168, 92),
    'm0': (60, 84, 120), 'm1': (92, 124, 168), 'm2': (156, 186, 216),
    # chalkboard
    'fl': (248, 160, 64), 'fy': (255, 236, 160), 'cw': (240, 228, 204), 'cW': (200, 184, 160),
    'k0': (30, 44, 40), 'k1': (40, 58, 52), 'k2': (54, 74, 66), 'ch': (226, 230, 220), 'cs': (150, 162, 150),
}

OUT = {     # outside, by mode
    'day_rain': dict(sky=[(150, 166, 178), (166, 180, 190), (178, 192, 198)], hill=[(92, 120, 104), (110, 138, 108), (130, 154, 112)],
                     field=(118, 142, 96), barn=(132, 76, 68), roof=(84, 52, 50), lit=None, tree=(64, 92, 72), mist=(196, 206, 212)),
    'night_rain': dict(sky=[(28, 34, 58), (36, 44, 70), (46, 54, 80)], hill=[(30, 42, 52), (38, 52, 58), (48, 62, 62)],
                       field=(40, 54, 52), barn=(70, 40, 46), roof=(40, 30, 40), lit=(250, 196, 104), tree=(24, 34, 40), mist=(70, 78, 98)),
    'day_clear': dict(sky=[(120, 176, 232), (150, 196, 240), (186, 218, 244)], hill=[(96, 150, 104), (120, 172, 100), (150, 192, 104)],
                      field=(140, 180, 88), barn=(176, 70, 54), roof=(96, 54, 48), lit=None, tree=(64, 118, 72), mist=None),
}
ROOM_LIGHT = {'day_rain': 1.0, 'night_rain': 0.62, 'day_clear': 1.05}
WARM = {'night_rain': (1.10, 0.92, 0.74)}            # lamp-lit at night


def shade(rgb, k, warm=(1, 1, 1)):
    return tuple(max(0, min(255, round(c * k * w))) for c, w in zip(rgb, warm))


# --------------------------------------------------------------------------- sprites (hand-placed pixels)
CAT = [                     # back view, sitting on the sill looking out
    "...k.......k...",
    "..kck.....kck..",
    "..kcck...kcck..",
    ".kcccckkkccccck",
    ".kcCccccccccCck",
    ".kcCCcccccccCck",
    "..kcCcccccccck.",
    "...kkcccccckk..",
    "...kcccccccck..",
    "..kcCccccccccck",
    ".kcCCcccccccCck",
    ".kcCccccccccCck",
    "kcCcccccccccCCk",
    "kcCcccccccccCCk",
    "kcCccccccccCCck",
    "kcccccccccCCcck",
    ".kkkkkkkkkkkkk.",
]
CAT_TAIL = [               # hangs over the sill edge
    "kck",
    "kck",
    "kcCk",
    ".kcCk",
    ".kcCk",
    "..kck",
    "..kck",
    "..kk.",
]
MUG = [
    ".kkkkkk..",
    "kMMMMMMkk",
    "kmMMMMmk.k",
    "kmMMMMmk.k",
    "kmmMMmmkk.",
    "kmmmmmmk..",
    ".kkkkkk...",
]
PLANT = [
    "....l..L.....",
    "..L.lL.Ll..L.",
    ".LlL.lLlL.LlL",
    "..LlLllLlLLl.",
    "L.lLlLlllLl.L",
    "LlLlLlLlLlLlL",
    ".kkkkkkkkkkk.",
    ".kTTTTTTTTtk.",
    "..kTTTTTTtk..",
    "..kTTTTTTtk..",
    "..kTTTTTttk..",
    "...kkkkkkk...",
]
CANDLE = [
    "..f..",
    ".fYf.",
    ".fYf.",
    "..k..",
    ".wwW.",
    ".wwW.",
    ".wwW.",
    ".wwW.",
    "kkkkk",
    "kbbbk",
]
SPR = {'k': 'ink', 'c': 'c2', 'C': 'c1', 'M': 'm2', 'm': 'm1', 'l': 'l2', 'L': 'l1', 'T': 't1', 't': 't0', 'f': 'fl', 'Y': 'fy', 'w': 'cw', 'W': 'cW', 'b': 'w3'}


def stamp(im, rows, x, y, k=1.0, warm=(1, 1, 1), extra=None):
    px = im.load()
    pal = dict(SPR, **(extra or {}))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                px[x + i, y + j] = shade(P[pal[ch]], k, warm) + (255,)


# --------------------------------------------------------------------------- scene
WIN = (14, 16, 80, 76)          # window outer frame box (x0, y0, x1, y1)
GLASS = (18, 20, 76, 72)
SILL_Y = 77


def outside(mode):
    o = OUT[mode]
    gw, gh = GLASS[2] - GLASS[0] + 1, GLASS[3] - GLASS[1] + 1
    im = Image.new('RGBA', (gw, gh), o['sky'][0] + (255,))
    d = ImageDraw.Draw(im)
    for i, y in enumerate((0, 12, 22)):                         # sky bands, dithered seams
        d.rectangle((0, y, gw, gh), fill=o['sky'][i])
        if i:
            for x in range(0, gw, 2):
                d.point((x + (y % 2), y), fill=o['sky'][i - 1])
    if mode == 'day_clear':                                    # a few calm clouds
        for cx, cy, w in ((10, 7, 9), (40, 4, 7)):
            d.rectangle((cx, cy, cx + w, cy + 2), fill=(240, 244, 248))
            d.rectangle((cx + 2, cy - 1, cx + w - 3, cy - 1), fill=(240, 244, 248))
            d.line((cx, cy + 3, cx + w, cy + 3), fill=(208, 222, 236))
    # three hill layers, smooth hand-tuned curves (pixel steps of 1)
    # far hill peaks in the upper panes, the middle one crossing the window bar, the near one below it
    hills = [(17, [3, 2, 1, 0, -1, -2, -2, -1, 0, 1, 2, 3, 3, 2, 1, 1, 2, 3, 4, 4]),
             (23, [0, 1, 2, 3, 3, 2, 1, 0, -1, -2, -3, -3, -2, -1, 0, 1, 1, 0, -1, -1]),
             (33, [2, 1, 0, -1, -1, -2, -2, -1, 0, 1, 2, 2, 1, 0, -1, -1, 0, 1, 2, 2])]
    for (base, prof), col in zip(hills, o['hill']):
        for x in range(gw):
            top = base + prof[(x * len(prof)) // gw]
            d.line((x, top, x, gh), fill=col)
    d.rectangle((0, 42, gw, gh), fill=o['field'])              # near field
    for x in range(0, gw, 4):                                  # furrows
        d.point((x + 1, 45), fill=shade(o['field'], 0.85))
        d.point((x + 3, 48), fill=shade(o['field'], 0.85))
    # barn (right), hand-placed
    bx, by = 38, 28
    d.polygon([(bx, by + 5), (bx + 6, by), (bx + 12, by + 5)], fill=o['roof'])
    d.rectangle((bx + 1, by + 5, bx + 11, by + 13), fill=o['barn'])
    d.rectangle((bx + 5, by + 9, bx + 7, by + 13), fill=shade(o['barn'], 0.6))      # door
    d.line((bx + 5, by + 9, bx + 7, by + 13), fill=shade(o['barn'], 0.8))
    if o['lit']:
        for gx, gy in ((bx + 2, by + 7), (bx + 5, by + 7), (bx + 3, by + 5), (bx + 4, by + 9)):
            d.point((gx, gy), fill=shade(o['lit'], 0.45))                         # soft glow
        d.rectangle((bx + 3, by + 6, bx + 4, by + 8), fill=o['lit'])                # one lit window
    else:
        d.rectangle((bx + 3, by + 6, bx + 4, by + 8), fill=shade(o['barn'], 0.55))
    # tree (left)
    tx, ty = 9, 24
    d.line((tx, ty + 6, tx, ty + 16), fill=shade(o['tree'], 0.7))
    for r, k in ((6, 1.0), (4, 1.15)):
        d.ellipse((tx - r, ty - r + 4, tx + r, ty + r + 2), fill=shade(o['tree'], k))
    # fence
    for x in range(0, gw, 6):
        d.line((x, 43, x, 49), fill=shade(o['field'], 0.55))
    d.line((0, 45, gw, 45), fill=shade(o['field'], 0.6))
    d.line((0, 47, gw, 47), fill=shade(o['field'], 0.6))
    if o['mist']:                                              # a thin veil of rain over the far hills
        for x in range(0, gw, 2):
            d.point((x, 15 + (x // 2) % 2), fill=o['mist'])
    return im


def rain_on_glass(mode, seed=4):
    """Still drops and streaks on the glass (the animation will slide them)."""
    import random
    rnd = random.Random(seed)
    gw, gh = GLASS[2] - GLASS[0] + 1, GLASS[3] - GLASS[1] + 1
    im = Image.new('RGBA', (gw, gh), T)
    d = ImageDraw.Draw(im)
    hi = (226, 236, 244, 255) if mode.startswith('day') else (150, 164, 196, 255)
    lo = (120, 140, 160, 255) if mode.startswith('day') else (40, 48, 76, 255)
    # few, deliberate drops: a bright cap, a body, a dark lip; some with a trail above
    drops = [(5, 6, 0), (14, 30, 6), (22, 12, 0), (35, 40, 9), (44, 8, 4), (52, 26, 0), (9, 46, 0),
             (28, 3, 0), (48, 47, 7), (39, 20, 0), (18, 22, 0), (56, 14, 5)]
    body = (184, 200, 214, 200) if mode.startswith('day') else (84, 96, 132, 220)
    for x, y, trail in drops:
        for j in range(trail):                                # trail: every other pixel, fading up
            if j % 2 == 0:
                d.point((x, y - 1 - j), fill=hi[:3] + (150 - 14 * j,))
        d.point((x, y), fill=hi)
        d.point((x, y + 1), fill=body)
        d.point((x + 1, y + 1), fill=body)
        d.point((x, y + 2), fill=lo)
        d.point((x + 1, y + 2), fill=lo)
    # falling rain outside, faint slanted streaks
    for _ in range(18):
        x, y = rnd.randint(0, gw), rnd.randint(0, 40)
        d.line((x, y, x - 1, y + 2), fill=(200, 212, 224, 70) if mode.startswith('day') else (120, 132, 168, 70))
    return im


def gingham(x, y):
    a, b = (x // 2) % 2, (y // 2) % 2
    return 'g0' if a and b else ('g1' if a or b else 'g2')


def scene(mode):
    k = ROOM_LIGHT[mode]
    warm = WARM.get(mode, (1, 1, 1))

    def c(name, kk=1.0):
        return shade(P[name], k * kk, warm) + (255,)

    im = Image.new('RGBA', (CW, CH), c('p2'))
    d = ImageDraw.Draw(im)
    # plaster texture: sparse hand-placed flecks
    for (x, y) in ((6, 30), (88, 40), (9, 92), (84, 98), (12, 120), (80, 126), (40, 88), (60, 136), (30, 140)):
        d.point((x, y), fill=c('p1'))
        d.point((x + 1, y), fill=c('p3'))
    # window: outside view, glass, frame
    im.alpha_composite(outside(mode), GLASS[:2])
    if 'rain' in mode:
        im.alpha_composite(rain_on_glass(mode), GLASS[:2])
    x0, y0, x1, y1 = WIN
    d.rectangle((x0, y0, x1, y0 + 3), fill=c('w2'))                  # frame top/bottom/sides
    d.rectangle((x0, y1 - 3, x1, y1), fill=c('w2'))
    d.rectangle((x0, y0, x0 + 3, y1), fill=c('w2'))
    d.rectangle((x1 - 3, y0, x1, y1), fill=c('w2'))
    mx, my = (GLASS[0] + GLASS[2]) // 2, (GLASS[1] + GLASS[3]) // 2
    d.rectangle((mx - 1, GLASS[1], mx + 1, GLASS[3]), fill=c('w2'))   # mullions
    d.rectangle((GLASS[0], my - 1, GLASS[2], my + 1), fill=c('w2'))
    for (a, b, e, f) in ((x0, y0, x1, y0), (x0, y0, x0, y1)):        # frame highlight (light from inside-left)
        d.line((a, b, e, f), fill=c('w3'))
    d.line((x0 + 3, y0 + 3, x1 - 3, y0 + 3), fill=c('w1'))            # inner shadow
    d.line((x0 + 3, y0 + 3, x0 + 3, y1 - 3), fill=c('w1'))
    d.line((mx + 1, GLASS[1], mx + 1, GLASS[3]), fill=c('w1'))
    d.line((GLASS[0], my + 1, GLASS[2], my + 1), fill=c('w1'))
    d.rectangle((x0 - 1, y0 - 1, x1 + 1, y1 + 1), outline=c('w0'))

    # sill
    d.rectangle((x0 - 6, SILL_Y, x1 + 6, SILL_Y + 2), fill=c('w3'))
    d.line((x0 - 6, SILL_Y, x1 + 6, SILL_Y), fill=c('w4'))
    d.rectangle((x0 - 6, SILL_Y + 3, x1 + 6, SILL_Y + 4), fill=c('w1'))
    d.line((x0 - 6, SILL_Y + 5, x1 + 6, SILL_Y + 5), fill=c('w0'))
    d.line((x0 - 4, SILL_Y + 6, x1 + 4, SILL_Y + 6), fill=c('p0'))   # shadow under the sill

    # curtain rod and gingham curtains, tied back
    d.rectangle((4, 9, 90, 10), fill=c('w1'))
    d.rectangle((2, 8, 4, 11), fill=c('w3'))
    d.rectangle((90, 8, 92, 11), fill=c('w3'))
    for side in (0, 1):
        for y in range(11, SILL_Y + 2):
            if y < 50:
                w = 13 - (y - 11) // 6                      # gathers in toward the tie at y 50
            elif y < 54:
                w = 6
            else:
                w = 6 + (y - 54) // 3                       # flares out below the tie
            for i in range(w):
                x = 5 + i if side == 0 else 89 - i
                col = gingham(x, y)
                if i == w - 1:
                    col = 'g0'                              # edge
                im.putpixel((x, y), c(col, 0.9 if (i % 4 == 3) else 1.0))
        tx = 5 if side == 0 else 84
        d.rectangle((tx, 50, tx + 5, 52), fill=c('w3'))         # tie-back band
        d.line((tx, 52, tx + 5, 52), fill=c('w1'))

    # cat on the sill (left pane), tail over the edge; mug and plant (right)
    stamp(im, CAT, 22, SILL_Y - len(CAT) + 1, k, warm, {'c': 'c2', 'C': 'c1'})
    stamp(im, CAT_TAIL, 33, SILL_Y + 1, k, warm, {'c': 'c2', 'C': 'c1'})
    stamp(im, MUG, 56, SILL_Y - len(MUG) + 1, k, warm)
    stamp(im, PLANT, 64, SILL_Y - len(PLANT) + 1, k, warm)
    if mode.startswith('night'):                                # candle on the sill: the room's warm light
        stamp(im, CANDLE, 44, SILL_Y - len(CANDLE) + 1, 1.0, (1, 1, 1))
        d.point((46, 56), fill=(250, 210, 130, 170))           # the flame's reflection in the glass
        d.point((46, 57), fill=(220, 140, 70, 120))
    if True:                                                   # steam (will be animated)
        for (x, y) in ((59, 66), (60, 64), (59, 62), (58, 60)):
            d.point((x, y), fill=(240, 240, 240, 150))

    # chalkboard
    bx0, by0, bx1, by1 = 16, 96, 78, 134
    d.rectangle((bx0, by0, bx1, by1), fill=c('w2'))
    d.line((bx0, by0, bx1, by0), fill=c('w3'))
    d.rectangle((bx0 + 2, by0 + 2, bx1 - 2, by1 - 2), fill=c('k1'))
    d.line((bx0 + 2, by0 + 2, bx1 - 2, by0 + 2), fill=c('k0'))
    for (x, y) in ((22, 126), (30, 104), (66, 128), (70, 101), (48, 129)):   # old chalk smudges
        d.line((x, y, x + 3, y), fill=c('k2'))
    d.rectangle((bx0 + 6, by1 + 1, bx1 - 6, by1 + 2), fill=c('w1'))       # chalk ledge
    d.rectangle((bx0 + 10, by1 - 1, bx0 + 13, by1), fill=c('ch', 0.9))     # chalk stick
    d.line((bx0 - 1, by0 - 1, bx0 - 1, by1 + 1), fill=c('w0'))
    d.line((bx1 + 1, by0 - 1, bx1 + 1, by1 + 1), fill=c('w0'))
    d.line((bx0 - 1, by1 + 1, bx1 + 1, by1 + 1), fill=c('w0'))
    # string and nail
    d.line((47, 88, bx0 + 8, by0), fill=c('w0'))
    d.line((47, 88, bx1 - 8, by0), fill=c('w0'))
    d.point((47, 87), fill=c('ink'))

    # wainscot
    d.rectangle((0, 142, CW, CH), fill=c('w2'))
    d.line((0, 141, CW, 141), fill=c('w4'))
    d.line((0, 142, CW, 142), fill=c('w3'))
    for x in range(0, CW, 16):
        d.line((x, 144, x, CH), fill=c('w1'))
        d.line((x + 1, 144, x + 1, CH), fill=c('w3'))
    for y in (150, 156):
        for x in range(3, CW, 7):
            d.point((x, y), fill=c('w1'))
    return im


def chalk_text(im, text, x, y, scale, col, dim):
    """Chalk digits: the 5x7 pixel font at `scale` canvas px, with a dimmer dusty edge pixel here and there."""
    px = im.load()
    cx = x
    for ch in text:
        rows = FONT.get(ch)
        if rows is None:
            cx += 3 * scale
            continue
        for j, row in enumerate(rows):
            for i, v in enumerate(row):
                if v in '#1':
                    for sy in range(scale):
                        for sx in range(scale):
                            dusty = (i * 7 + j * 3 + sx + sy * 2 + cx) % 9 == 0
                            px[cx + i * scale + sx, y + j * scale + sy] = (dim if dusty else col) + (255,)
        cx += (len(rows[0]) + 1) * scale
    return cx


def mock(mode, time='10:58', date='WED 16'):
    im = scene(mode)
    k = ROOM_LIGHT[mode]
    warm = WARM.get(mode, (1, 1, 1))
    ch, cs = shade(P['ch'], max(k, 0.85), warm), shade(P['cs'], max(k, 0.85), warm)
    end = chalk_text(Image.new('RGBA', (200, 40)), time, 0, 0, 2, ch, cs)
    chalk_text(im, time, (CW - end) // 2 + 1, 102, 2, ch, cs)
    end = chalk_text(Image.new('RGBA', (200, 40)), date, 0, 0, 1, ch, cs)
    chalk_text(im, date, (CW - end) // 2 + 1, 122, 1, cs, cs)
    big = im.resize((CW * S, CH * S), Image.NEAREST)
    screen = Image.new('RGBA', (286, 482), big.getpixel((0, CH * S - 1)))
    screen.alpha_composite(big, (0, 1))
    return screen


if __name__ == '__main__':
    os.makedirs('designs/rainy_window', exist_ok=True)
    shots = []
    for mode, tm in (('day_rain', '10:58'), ('night_rain', '11:42'), ('day_clear', '3:15')):
        s = mock(mode, tm)
        s.save(f'designs/rainy_window/mock_{mode}.png')
        shots.append(s)
    sheet = Image.new('RGB', (3 * 286 + 24, 482), 'white')
    for i, s in enumerate(shots):
        sheet.paste(s.convert('RGB'), (i * 298, 0))
    sheet.save('designs/rainy_window/mockups.png')
    print('wrote designs/rainy_window/mockups.png')
