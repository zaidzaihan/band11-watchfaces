"""Meadow, sky edition: the scene follows the hour, the moon and the weather, with characters.

Values the Band 11 reports (lab_values.py, lab_hours.py): 99 hour 0-23 (ignores the 12/24 h setting),
116 moon phase (8), 53 weather type (11). (119 sun state resets at midnight, so it is not used.)

Layers, bottom to top (each list follows one value; the topmost image wins):
  bg element:    night scene (stars, camp, kid asleep)                     static
  time element:  moon            list on 116 (8 phases, drawn on a patch of night sky)
                 scene by hour   list on 99   day / golden / none (night shows through)
                 AOD props       list on 99   (ambient only) fishing by day, camp by night
                 weather         list on 53   rain/thunder/snow/haze/fog/overcast overlays
                 dialogue box, clock + date
                 rain            animation switched by 53 (plays for rain and thunder)
                 clouds, birds, grass, sparkle, arrow animations
  later element: night tint      list on 99   turns the clouds moonlit at night
Usage: python3 -I meadow_life.py [out_dir]
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
from meadow import (C, T, LW, LH, W, H, rgba, up, glyph, word, cloud_band,  # noqa: E402
                    tufts_frame, dialog_box)
from PIL import Image, ImageChops, ImageDraw  # noqa: E402

TITLE = 'Meadow Life'

SKY = {
    'day': [(112, 176, 248), (136, 192, 248), (160, 208, 248), (184, 224, 248)],
    'golden': [(104, 96, 176), (200, 112, 136), (240, 152, 104), (248, 200, 120)],
    'night': [(16, 20, 48), (24, 32, 72), (32, 44, 92), (44, 60, 112)],
}
LAND = {   # multiply land colours per mode
    'day': (1.0, 1.0, 1.0),
    'golden': (1.08, 0.86, 0.66),
    'night': (0.30, 0.38, 0.62),
}

# ------------------------------------------------------------------ sprites (original pixel art)
PAL = {
    'k': (40, 40, 56), 'h': (236, 204, 112), 'H': (200, 160, 72), 'r': (208, 72, 64),
    's': (248, 204, 164), 'S': (216, 160, 120), 'e': (40, 40, 56),
    'b': (72, 128, 216), 'B': (48, 88, 168), 'p': (128, 96, 64), 'P': (96, 68, 48),
    'w': (248, 248, 244), 'W': (208, 208, 216), 'n': (40, 40, 56), 'o': (176, 112, 64), 'O': (136, 80, 48),
    'g': (104, 144, 72), 'G': (72, 112, 56),
    't': (232, 120, 64), 'T': (184, 80, 48), 'f': (248, 200, 72), 'F': (240, 112, 48),
    'l': (120, 88, 56), 'L': (88, 60, 40), 'm': (96, 160, 224),
}

KID_SIT = [            # sitting, facing right, straw hat
    "....kkkkk...",
    "...khhhhhk..",
    "..khhhhhhhk.",
    ".kkrrrrrrrkk",
    "khhhhhhhhhhk",
    ".kkssssssk..",
    "..ksssesk...",
    "..kSsssSk...",
    "...kssk.....",
    "..kbbbbbk...",
    ".kbbbbbbbsk.",
    ".kbBbbbbbk..",
    "..kBBBBBk...",
    "..kpppppkkk.",
    "..kpppppppsk",
    "..kPPPPPPPkk",
    "...kk....kk.",
]
DOG_SIT = [            # small white dog sitting, facing left
    ".kk..kk...",
    "kOOkkOOk..",
    "kwwwwwwk..",
    "kwewwewk..",
    "kwwnnwwk..",
    ".kwwwwk...",
    "..kwwwk.kk",
    ".kwwwwwkwk",
    ".kwWwWwwk.",
    ".kk.kk.kk.",
]
DOG_CURL = [           # curled up asleep
    "...kkkkk...",
    "..kwwwwwk..",
    ".kOwwwwwwk.",
    "kOOwwwWwwwk",
    "kwkwwwwwWwk",
    ".kkkkkkkkk.",
]
KID_SLEEP = [          # in a sleeping bag, head on the left
    "..kkkk...........",
    ".khhhhk..........",
    "krrrrrrkkkkkkkkk.",
    "kssssskmmmmmmmmmk",
    "kseskskmmmmmmmmmk",
    ".kkkkkkkkkkkkkkkk",
]
TENT = [
    ".......kk.......",
    "......kttk......",
    ".....kttTTk.....",
    "....kttTTTTk....",
    "...kttTTkTTTk...",
    "..kttTTkkkTTTk..",
    ".kttTTk...kTTTk.",
    "kttTTTk...kTTTTk",
    "kkkkkkkkkkkkkkkk",
]
FIRE = [
    "...f...",
    "..fFf..",
    ".fFfFf.",
    ".FfFfF.",
    "..FfF..",
    "lLlllLl",
    ".ll.ll.",
]


def sprite(rows, tint=(1, 1, 1)):
    im = Image.new('RGBA', (len(rows[0]), len(rows)), T)
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                c = PAL[ch]
                px[x, y] = tuple(min(255, round(c[i] * tint[i])) for i in range(3)) + (255,)
    return im


def tint(c, mul):
    return tuple(min(255, round(c[i] * mul[i])) for i in range(3))


# ------------------------------------------------------------------ scene per mode
def scene(mode):
    m = LAND[mode]
    L = {k: tint(v, m) for k, v in C.items()}
    rnd = random.Random(3)
    im = Image.new('RGBA', (LW, LH), rgba(SKY[mode][0]))
    d = ImageDraw.Draw(im)
    bands = [0, 40, 66, 84]
    for i, y in enumerate(bands):
        d.rectangle((0, y, LW, 110), fill=rgba(SKY[mode][i]))
        if i:
            for x in range(0, LW, 2):
                d.point((x + (y % 2), y), fill=rgba(SKY[mode][i - 1]))
    if mode == 'night':
        srnd = random.Random(11)
        for _ in range(55):
            x, y = srnd.randint(0, LW - 1), srnd.randint(0, 88)
            d.point((x, y), fill=rgba((248, 248, 255) if srnd.random() < 0.3 else (160, 176, 224)))
    if mode == 'golden':
        d.ellipse((26, 78, 50, 102), fill=rgba((255, 224, 136)))      # low sun behind the hills
        d.ellipse((30, 82, 46, 98), fill=rgba((255, 244, 200)))
    # far mountains
    for x in range(LW):
        top = 92 + int(6 * math.sin(x / 13.0) + 4 * math.sin(x / 5.3 + 1))
        d.line((x, top, x, 112), fill=rgba(L['hill_far'] if (x // 3) % 5 else L['hill_far2']))
    for x in range(LW):
        top = 104 + int(5 * math.sin(x / 19.0 + 2) + 2 * math.sin(x / 7.0))
        d.line((x, top, x, 124), fill=rgba(L['hill']))
        d.point((x, top), fill=rgba(L['hill_dk']))
    x = -2
    while x < LW + 4:
        r = rnd.randint(4, 6)
        y = 116 - r + rnd.randint(-1, 1)
        d.ellipse((x - r, y - r, x + r, y + r), fill=rgba(L['tree_dk']))
        d.ellipse((x - r + 1, y - r, x + r - 1, y + r - 2), fill=rgba(L['tree']))
        x += r + rnd.randint(3, 6)
    d.rectangle((0, 120, LW, LH), fill=rgba(L['grass']))
    for y in range(120, LH):
        for x in range((y * 7) % 9, LW, 9):
            if rnd.random() < 0.6:
                d.point((x, y), fill=rgba(L['grass2']))
    for y in range(124, LH):
        t = (y - 124) / (LH - 124)
        cx = 92 - 40 * t + 8 * math.sin(y / 14.0)
        hw = 2 + 16 * t
        d.line((cx - hw, y, cx + hw, y), fill=rgba(L['path']))
        d.point((cx - hw, y), fill=rgba(L['path_dk']))
        d.point((cx + hw, y), fill=rgba(L['path_dk']))
    water = {'day': C['water'], 'golden': (232, 160, 128), 'night': (40, 56, 112)}[mode]
    d.ellipse((92, 140, 136, 160), fill=rgba(tint(C['water_dk'], m)))
    d.ellipse((93, 141, 135, 158), fill=rgba(water))
    hl = {'day': C['water_lt'], 'golden': (248, 208, 160), 'night': (200, 200, 168)}[mode]
    d.line((100, 145, 112, 145), fill=rgba(hl))
    d.line((116, 150, 126, 150), fill=rgba(hl))
    for _ in range(40):
        fx, fy = rnd.randint(2, LW - 3), rnd.randint(128, 186)
        if im.getpixel((fx, fy))[:3] not in (L['grass'], L['grass2']):
            continue
        col = tint(rnd.choice((C['flower_r'], C['flower_y'], C['flower_w'])), m)
        d.point((fx, fy), fill=rgba(col))
        d.point((fx, fy + 1), fill=rgba(L['grass_dk']))

    # ---- characters ----
    st = {'day': (1, 1, 1), 'golden': (1.05, 0.9, 0.75), 'night': (0.5, 0.55, 0.8)}[mode]
    if mode == 'day':
        im.alpha_composite(sprite(KID_SIT, st), (78, 136))
        # fishing rod and line into the pond, bobber
        d.line((89, 146, 104, 132), fill=rgba((112, 80, 48)))
        d.line((104, 132, 108, 150), fill=rgba((232, 232, 232)))
        im.alpha_composite(sprite(DOG_SIT, st), (66, 144))
    elif mode == 'golden':
        im.alpha_composite(sprite(KID_SIT, st), (78, 136))
        im.alpha_composite(sprite(DOG_SIT, st), (66, 144))
    else:
        # camp on the open grass left of the path, clear of the swaying tufts
        fx, fy = 33, 147                                   # fire centre
        glow = Image.new('RGBA', (LW, LH), T)
        gd = ImageDraw.Draw(glow)
        for r, alpha in ((16, 36), (11, 52), (7, 70)):    # dithered rings of warm light
            for y in range(fy - r, fy + r + 1):
                for x in range(fx - 2 * r, fx + 2 * r + 1):
                    if ((x - fx) / 2) ** 2 + (y - fy) ** 2 <= r * r and (x + y) % 2 == 0:
                        gd.point((x, y), fill=(248, 168, 80, alpha))
        im.alpha_composite(glow)
        im.alpha_composite(sprite(TENT, st), (4, 128))
        im.alpha_composite(sprite(FIRE[5:]), (fx - 3, fy))             # logs; flames are animated
        im.alpha_composite(sprite(KID_SLEEP, st), (40, 150))
        im.alpha_composite(sprite(DOG_CURL, st), (18, 150))
    return im


# ------------------------------------------------------------------ small life: fire, fireflies, z z z, bobber
FIRE_XY = (33, 147)                     # fire centre (low-res), as in scene()
FLAMES = [
    ["...f...", "..fFf..", ".fFfFf.", ".FfFfF.", "..FfF.."],
    ["..f....", "..Ff.f.", ".fFfFf.", ".FfFfF.", "..FfF.."],
    ["....f..", ".f.fF..", ".fFfFf.", ".FFfFF.", "..FfF.."],
    [".......", "..fFf..", ".fFfFf.", ".FfFfF.", "..FfF.."],
]


def fire_frames():
    """6 frames: the flames flicker between 4 shapes, embers drift up and fade. Returns (frames, low-res pos)."""
    fx, fy = FIRE_XY
    ox, oy = fx - 6, fy - 18                    # frame origin
    out = []
    for f, shape in enumerate((0, 1, 0, 2, 3, 1)):
        im = Image.new('RGBA', (13, 19), T)
        im.alpha_composite(sprite(FLAMES[shape]), (fx - 3 - ox, fy - 5 - oy))
        d = ImageDraw.Draw(im)
        for ph, dx in ((0, 0), (2, 2), (4, -2)):            # embers
            h = (f + ph) % 6
            y = fy - 7 - 2 * h - oy
            x = fx + dx + (1 if (h // 2) % 2 else 0) - ox
            a = 230 - 35 * h
            d.point((x, y), fill=(248, 168 if h < 3 else 120, 72, a))
        out.append(im)
    return out, (ox, oy)


def firefly_frames(zone, seed, n=16, count=5):
    """Fireflies drifting on closed loops in a zone (x0, y0, x1, y1), blinking softly; n frames loop."""
    x0, y0, x1, y1 = zone
    rnd = random.Random(seed)
    flies = [(rnd.uniform(4, x1 - x0 - 4), rnd.uniform(3, y1 - y0 - 3), rnd.uniform(2, 5), rnd.uniform(1, 3),
              rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.choice((1, 2)), rnd.uniform(0, 6.28)) for _ in range(count)]
    out = []
    for f in range(n):
        im = Image.new('RGBA', (x1 - x0, y1 - y0), T)
        d = ImageDraw.Draw(im)
        t = 2 * math.pi * f / n
        for cx, cy, ax, ay, p, q, k, r in flies:
            x = round(cx + ax * math.sin(t + p))
            y = round(cy + ay * math.sin(2 * t + q))
            b = 0.5 + 0.5 * math.sin(k * t + r)
            if b < 0.25:
                continue                                   # off in the dark part of its blink
            d.point((x, y), fill=(232, 248, 136, int(120 + 135 * b)))
            if b > 0.6:
                for hx, hy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    d.point((x + hx, y + hy), fill=(160, 200, 64, int(90 * b)))
        out.append(im)
    return out, (x0, y0)


def zzz_frames(n=8):
    """Little z's rising from the sleeping kid and fading."""
    ox, oy = 44, 124
    z = ["###", ".#.", "###"]
    out = []
    for f in range(n):
        im = Image.new('RGBA', (20, 26), T)
        px = im.load()
        for ph in (0, 4):
            h = (f + ph) % n                              # 0..7 rising
            x, y = 2 + h * 2 // 1 + (h // 3), 22 - h * 3
            a = max(0, 220 - 28 * h)
            for yy, row in enumerate(z):
                for xx, ch in enumerate(row):
                    if ch == '#' and 0 <= x + xx < 20 and 0 <= y + yy < 26:
                        px[x + xx, y + yy] = (208, 216, 248, a)
        out.append(im)
    return out, (ox, oy)


BOBBER_XY = (108, 150)


def bobber_frames(n=8):
    """The bobber bobs and sends out a ripple ring now and then."""
    bx, by = BOBBER_XY
    ox, oy = bx - 9, by - 4
    out = []
    for f in range(n):
        im = Image.new('RGBA', (19, 10), T)
        d = ImageDraw.Draw(im)
        dip = 1 if f in (2, 3, 6) else 0
        if f < 5:                                          # ripple ring grows and fades
            r = 2 + f
            d.ellipse((bx - 2 * r - ox, by + 1 - r // 2 - oy, bx + 2 * r - ox, by + 1 + r // 2 - oy),
                      outline=(200, 228, 248, 200 - 36 * f))
        d.point((bx - ox, by + dip - oy), fill=rgba((232, 72, 64)))
        d.point((bx - ox, by + 1 + dip - oy), fill=rgba((248, 248, 248)))
        out.append(im)
    return out, (ox, oy)


FIREFLY_ZONES = [(46, 116, 88, 142), (96, 162, 140, 186)]


# ------------------------------------------------------------------ always-on display
AOD_DIM = 0.65                          # AOD brightness of the props


def aod_props(mode):
    """The characters and props of the scene on black (transparent), dimmed, at their scene positions."""
    im = Image.new('RGBA', (LW, LH), T)
    d = ImageDraw.Draw(im)
    st = (AOD_DIM,) * 3

    def c(rgb):
        return rgba(tuple(int(v * AOD_DIM) for v in rgb))

    if mode == 'day':
        d.ellipse((92, 140, 136, 160), outline=c((56, 96, 168)))           # faint pond rim
        d.line((100, 145, 112, 145), fill=c((96, 144, 216)))
        d.line((116, 150, 126, 150), fill=c((96, 144, 216)))
        im.alpha_composite(sprite(KID_SIT, st), (78, 136))
        d.line((89, 146, 104, 132), fill=c((112, 80, 48)))
        d.line((104, 132, 108, 150), fill=c((200, 200, 200)))
        d.point((108, 150), fill=c((232, 72, 64)))
        im.alpha_composite(sprite(DOG_SIT, st), (66, 144))
    else:
        fx, fy = 33, 147
        for r, col in ((11, (72, 40, 16)), (7, (104, 56, 20))):          # sparse ember glow
            for y in range(fy - r, fy + r + 1):
                for x in range(fx - 2 * r, fx + 2 * r + 1):
                    if ((x - fx) / 2) ** 2 + (y - fy) ** 2 <= r * r and x % 4 == 0 and y % 2 == 0:
                        d.point((x, y), fill=rgba(col))
        im.alpha_composite(sprite(TENT, st), (4, 128))
        im.alpha_composite(sprite(FIRE, (0.85, 0.85, 0.85)), (fx - 3, fy - 5))
        im.alpha_composite(sprite(KID_SLEEP, st), (40, 150))
        im.alpha_composite(sprite(DOG_CURL, st), (18, 150))
    return im


# ------------------------------------------------------------------ moon and weather
MOON_BOX = (100, 44, 122, 66)          # low-res patch of night sky that holds the moon (below the clouds)
MOON_C, MOON_R = (111, 55), 7


def moon_phases(night):
    """8 images (index = Huawei moon phase 0..7: new, waxing crescent, first quarter, waxing gibbous,
    full, waning gibbous, last quarter, waning crescent), each the night-sky patch with that moon."""
    out = []
    lit, dark, rim = (248, 244, 216), (52, 60, 96), (72, 80, 120)
    for p in range(8):
        im = night.crop(MOON_BOX).copy()
        px = im.load()
        k = math.cos(p * math.pi / 4)
        cx, cy = MOON_C[0] - MOON_BOX[0], MOON_C[1] - MOON_BOX[1]
        for y in range(im.height):
            for x in range(im.width):
                nx, ny = (x - cx + 0.5) / MOON_R, (y - cy + 0.5) / MOON_R
                if nx * nx + ny * ny > 1:
                    continue
                sd = math.sqrt(max(0.0, 1 - ny * ny))
                on = (nx > k * sd) if p < 4 else (p == 4 or nx < -k * sd)
                if p == 0:
                    on = False
                edge = nx * nx + ny * ny > 0.72
                px[x, y] = rgba(lit if on else (rim if edge else dark))
        out.append(im)
    return out


def weather_overlays():
    """Overlay per Huawei weather type 0..10 (None = nothing): unknown, sunny day, sunny night, overcast,
    cloudy, rain, thunder, snow, dust storm, hazy, fog. Covers the scene above the dialogue box."""
    top = 188

    def tint(rgb, a):
        im = Image.new('RGBA', (LW, LH), T)
        ImageDraw.Draw(im).rectangle((0, 0, LW, LH), fill=rgb + (a,))     # whole screen; the dialogue box is drawn on top
        return im

    def rain(base_a, seed):
        im = tint((36, 48, 80), base_a)
        d = ImageDraw.Draw(im)
        rnd = random.Random(seed)
        x = -4                                    # heavy rain clouds low over the sky
        while x < LW + 6:
            r = rnd.randint(6, 10)
            d.ellipse((x - r, 6 - r // 2, x + r, 6 + r + 4), fill=(72, 80, 100, 200))
            d.ellipse((x - r + 2, 4 - r // 2, x + r - 2, 4 + r), fill=(96, 104, 124, 200))
            x += r + rnd.randint(2, 5)
        for cx, cy, rw in ((104, 149, 4), (122, 153, 3), (113, 145, 2)):   # ripples on the pond
            d.ellipse((cx - rw * 2, cy - rw, cx + rw * 2, cy + rw), outline=(200, 216, 240, 150))
        for px_, py_ in ((84, 168), (72, 182), (66, 176)):                   # puddles on the path
            d.ellipse((px_ - 4, py_ - 1, px_ + 4, py_ + 1), fill=(120, 150, 200, 120))
        return im

    def snow():
        im = tint((200, 208, 224), 40)
        d = ImageDraw.Draw(im)
        rnd = random.Random(5)
        for _ in range(60):
            d.point((rnd.randint(0, LW), rnd.randint(0, top)), fill=(255, 255, 255, 230))
        return im

    def haze(rgb, a):
        im = tint(rgb, a)
        d = ImageDraw.Draw(im)
        for y in range(80, top, 6):               # dithered mist bands low over the land
            for x in range((y // 6) % 2, LW, 2):
                d.point((x, y), fill=rgb + (min(255, a + 60),))
        return im

    thunder = rain(110, 9)
    ImageDraw.Draw(thunder).line((30, 10, 26, 22, 31, 22, 25, 38), fill=(255, 244, 160, 230))   # a bolt
    return [None, None, None, tint((150, 156, 170), 55), None, rain(80, 7), thunder, snow(),
            haze((200, 168, 120), 80), haze((210, 210, 220), 70), haze((230, 232, 236), 100)]


RAIN_TOP = 188                         # rain falls over the scene, above the dialogue box
# Rain with depth, in one full-area layer: (velocity per frame, streak length, colour, drops per 1000 px^2).
# After 5 frames each drop has moved 5 * velocity, so the pattern of each depth repeats along that vector
# (seamless loop); across the width the drops are random.
RAIN_DEPTHS = [((-2, 5), 3, (168, 184, 220, 120), 5.0),       # far: slow, short, faint
               ((-3, 8), 5, (192, 206, 240, 170), 3.0),       # mid
               ((-4, 11), 8, (220, 230, 252, 225), 1.6)]      # near: fast, long, bright
HOUR_MODE = ['night'] * 7 + ['golden'] + ['day'] * 10 + ['golden'] * 2 + ['night'] * 4   # by 24 h hour
assert len(HOUR_MODE) == 24
# Code 99 is named DATA_LUNAR_TWELVE_HOURS in Huawei's spec: twelve 2-hour periods, 0 = 23:00-00:59,
# 1 = 01:00-02:59 ... 11 = 21:00-22:59. If the band confirms that, build with --periods:
#   0-3 night (23:00-06:59), 4 golden dawn (07:00-08:59), 5-8 day (09:00-16:59), 9 golden (17:00-18:59),
#   10-11 night (19:00-22:59)
PERIOD_MODE = ['night'] * 4 + ['golden'] + ['day'] * 4 + ['golden'] + ['night'] * 2
assert len(PERIOD_MODE) == 12
PERIODS = '--periods' in sys.argv
TOP_BAND = 40                           # low-res rows 0-39: top sky band, tinted at night


def rain_frames(seed, n=5):
    rnd = random.Random(seed)
    frames = [Image.new('RGBA', (LW, RAIN_TOP), T) for _ in range(n)]
    draws = [ImageDraw.Draw(fr) for fr in frames]
    for (vx, vy), length, color, density in RAIN_DEPTHS:
        px_, py_ = n * vx, n * vy                    # period vector of this depth
        rows = RAIN_TOP // py_ + 3
        span = LW + rows * -px_ + 20                 # x range so shifted copies still cover the width
        count = round(density * span * py_ / 1000)
        norm = math.hypot(vx, vy)
        ex, ey = vx / norm * length, vy / norm * length
        for _ in range(count):
            x0, y0 = rnd.uniform(0, span), rnd.uniform(0, py_)
            for r in range(-2, rows):
                bx, by = x0 + r * px_, y0 + r * py_
                for f in range(n):
                    x, y = bx + f * vx, by + f * vy
                    if -10 < x < LW + 10 and -10 < y < RAIN_TOP + 2:
                        draws[f].line((round(x), round(y), round(x + ex), round(y + ey)), fill=color)
    return frames


def night_tint():
    """Translucent night-sky tint over the top sky band: turns the white clouds moonlit at night. Its colour
    is the night sky's top colour, so the sky itself looks unchanged under it."""
    return Image.new('RGBA', (LW, TOP_BAND), SKY['night'][0] + (110,))


# ------------------------------------------------------------------ build
def build(font_dir, out_dir, previews=None):
    scenes = {mode: scene(mode) for mode in ('day', 'golden', 'night')}
    box, (bx0, by0, bx1, by1) = dialog_box()

    anims = []
    # night life: in the background element, under the day/golden scene (covered by day, seen at night)
    night_anims = []
    fr, pos = fire_frames(); night_anims.append(([up(f) for f in fr], (2 * pos[0], 2 * pos[1]), 140))
    for zi, zone in enumerate(FIREFLY_ZONES):
        fr, pos = firefly_frames(zone, seed=40 + zi)
        night_anims.append(([up(f) for f in fr], (2 * pos[0], 2 * pos[1]), 220))
    fr, pos = zzz_frames(); night_anims.append(([up(f) for f in fr], (2 * pos[0], 2 * pos[1]), 380))
    # bobber: always plays in the time element; a pond patch keyed on the hour hides it at night / golden
    fr, bpos = bobber_frames()
    bobber = ([up(f) for f in fr], (2 * bpos[0], 2 * bpos[1]), 260)
    period, band_h = 96, 30
    band = cloud_band(period, band_h, seed=7)
    # semi-transparent clouds pick up the sky colour: white by day, warm at golden hour, moonlit at night
    r, g, b, a = band.split()
    band = Image.merge('RGBA', (r, g, b, a.point(lambda v: v * 200 // 255)))
    tiles = (LW + period) // period + 2
    strip = Image.new('RGBA', (tiles * period, band_h), T)
    for k in range(tiles):
        strip.alpha_composite(band, (k * period, 0))
    anims.append(([up(strip.crop((3 * f, 0, 3 * f + LW, band_h))) for f in range(32)], (0, 22), 630))

    bird_h, bird_frames = 18, []
    for f in range(48):
        fr = Image.new('RGBA', (LW, bird_h), T)
        d = ImageDraw.Draw(fr)
        if f < 30:
            for i, (dx, dy) in enumerate(((0, 0), (-9, 5))):
                x = -12 + f * 5.5 + dx
                y = 5 + dy + round(2 * math.sin(f / 3.0 + i))
                wing = -2 if (f + i) % 4 < 2 else 1
                d.line((x - 3, y + wing, x, y), fill=rgba(C['bird']))
                d.line((x, y, x + 3, y + wing), fill=rgba(C['bird']))
        bird_frames.append(up(fr))
    anims.append((bird_frames, (0, 98), 140))

    # wind blows left (the clouds drift left): tufts lean left and only flex a little with gusts
    sway = [-1, -1, -1, -2, -2, -2, -1, -1]
    ty0, ty1 = 158, 190
    anims.append(([up(tufts_frame(lv).crop((0, ty0, LW, ty1))) for lv in sway], (0, 2 * ty0), 260))

    sp, spots = [], [(104, 147), (121, 152), (110, 155), (128, 146)]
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
    anims.append((sp, (180, 278), 300))

    arrow = Image.new('RGBA', (7, 5), T)
    ImageDraw.Draw(arrow).polygon(((0, 0), (6, 0), (3, 3)), fill=rgba(C['box_line']))
    anims.append(([up(arrow), up(Image.new('RGBA', (7, 5), T))], (2 * (bx1 - 12), 2 * (by1 - 9)), 500))

    S, SD = 4, 2
    dig = [glyph(str(i), S, C['text'], C['text_sh'], cell=6) for i in range(10)]
    colon = glyph(':', S, C['text'], C['text_sh'], cell=4)
    cw = dig[0].width
    tx = (W - (4 * cw + colon.width)) // 2 + 14
    ty = 2 * by0 + 22
    xs = [tx, tx + cw, tx + 2 * cw + colon.width, tx + 3 * cw + colon.width]
    days = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    wd = [word(w, SD, C['text'], C['text_sh']) for w in days]
    ddig = [glyph(str(i), SD, C['text'], C['text_sh'], cell=6) for i in range(10)]
    dx, dy = 2 * bx0 + 14, 2 * by0 + 12
    dim = (120, 128, 140)
    dig_aod = [glyph(str(i), S, dim, None, cell=6) for i in range(10)]
    colon_aod = glyph(':', S, dim, None, cell=4)

    images = []

    seen = {}

    def add(im):                       # identical images share one entry (saves the band's memory)
        key = (im.size, im.mode, im.tobytes())
        if key not in seen:
            images.append(im)
            seen[key] = f'{len(images):03d}'
        return seen[key]

    blank_prev = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank_prev.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank_prev)
    n_none = add(Image.new('RGBA', (1, 1), (0, 0, 0, 0)))          # "nothing" entry in the hour lists
    # scenes: crop to the area above the dialogue box's bottom; the box is drawn over them
    n_day = add(up(scenes['day']))
    n_night = add(up(scenes['night']))
    n_golden = add(up(scenes['golden']))
    moons = [add(up(m)) for m in moon_phases(scenes['night'])]
    rain_set = [add(up(fr)) for fr in rain_frames(seed=21)]
    n_tint = add(up(night_tint()))
    n_clear = add(Image.new('RGBA', (1, 1), T))
    weather = weather_overlays()
    wx_imgs = {}
    hole = Image.new('L', (LW, LH), 0)
    hole.paste(box.split()[3], (bx0, by0))
    keep = hole.point(lambda v: 0 if v else 255)
    for i, ov in enumerate(weather):
        if ov is not None:
            ov = ov.copy()
            ov.putalpha(ImageChops.darker(ov.split()[3], keep))
            big = up(ov)
            wb = big.getbbox()
            wx_imgs[i] = (add(big.crop(wb)), wb[:2])
    box_big = up(box)
    bb = box_big.getbbox()
    n_box = add(box_big.crop(bb))
    def crop_anim(frames, pos):
        """Crop all frames to the area any frame uses (memory is width x height x frames)."""
        box = None
        for f in frames:
            b = f.getbbox()
            if b:
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        if box is None:
            return frames, pos
        return [f.crop(box) for f in frames], (pos[0] + box[0], pos[1] + box[1])

    anims_cropped = [(*crop_anim(frames, pos), iv) for frames, pos, iv in anims + [bobber]]
    night_names = [([add(f) for f in frames], pos, iv)
                   for frames, pos, iv in [(*crop_anim(fr_, p_), iv_) for fr_, p_, iv_ in night_anims]]
    anim_names = [([add(f) for f in frames], pos, iv) for frames, pos, iv in anims_cropped]
    dn = [add(i) for i in dig]
    n_colon = add(colon)
    wdn = [add(i) for i in wd]
    ddn = [add(i) for i in ddig]
    dn_aod = [add(i) for i in dig_aod]
    n_colon_aod = add(colon_aod)
    aod_imgs = {}
    for mode in ('day', 'night'):
        big = up(aod_props(mode))
        aod_imgs[mode] = big
    # both entries of the AOD list share one position: crop to the union of both
    ab = None
    for big in aod_imgs.values():
        b = big.getbbox()
        ab = b if ab is None else (min(ab[0], b[0]), min(ab[1], b[1]), max(ab[2], b[2]), max(ab[3], b[3]))
    n_aod_day, n_aod_night = (add(aod_imgs[m].crop(ab)) for m in ('day', 'night'))

    def img(i, name, x, y, aod):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod)])])

    def lst(i, names, x, y, src, aod):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod)])])

    def animated(idx, names, pos, interval):
        ordered = [*[(1, n) for n in names], (2, [(1, pos[0]), (2, pos[1])]),
                   (3, interval), (4, 100), (5, 1), (6, 0), (7, 0), (8, 0)]
        unused = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
        return (9, [(1, idx), (2, 11), (3, ordered), (4, unused)])

    # Scene by the 24-hour hour (code 99, 0-23, independent of the band's 12/24 h setting; lab_hours.py).
    # Malaysia: sunrise ~7:10, sunset ~19:10 all year.
    mode_by_hour = list(PERIOD_MODE) if PERIODS else [HOUR_MODE[h] for h in range(24)]
    scene_by_hour = [{'day': n_day, 'golden': n_golden, 'night': n_none}[m] for m in mode_by_hour]
    aod_by_hour = [n_aod_night if m == 'night' else n_aod_day for m in mode_by_hour]
    tint_by_hour = [n_tint if m == 'night' else n_none for m in mode_by_hour]
    pb_box = (bpos[0], bpos[1], bpos[0] + 19, bpos[1] + 10)
    patch = {m: add(up(scenes[m].crop(pb_box))) for m in ('golden', 'night')}
    patch_by_hour = [patch.get(m, n_none) for m in mode_by_hour]
    bg = [(1, 0), (2, 0), (4, n_prev),
          img(0, n_black, 0, 0, 0),
          img(1, n_night, 0, 0, 0)]
    for i, (names, pos, iv) in enumerate(night_names):     # night life, under the day scene
        bg.append(animated(2 + i, names, pos, iv))

    t = [(1, 1), (2, 0), (4, b''),
         lst(0, moons, 2 * MOON_BOX[0], 2 * MOON_BOX[1], 116, 0),
         lst(1, scene_by_hour, 0, 0, 99, 0),                          # day / golden over the night base
         lst(2, aod_by_hour, ab[0], ab[1], 99, 1)]                    # AOD only: props by hour
    k = 3
    # weather: one list per overlay position is not needed; all overlays share the top-left of the scene,
    # so pad each to a full-width image list on code 53 (entries without an overlay show nothing)
    wx_full = []
    for i in range(11):
        if i in wx_imgs:
            name, (wx, wy) = wx_imgs[i]
            wx_full.append((name, wx, wy))
        else:
            wx_full.append((n_none, 0, 0))
    # all overlays start at (0, 0) (full width, from the top), so one list works
    assert all(x == 0 and y == 0 for n, x, y in wx_full if n != n_none), wx_full
    t.append(img(k, n_box, *bb[:2], 0)); k += 1
    for aod, names, cn in ((0, dn, n_colon), (1, dn_aod, n_colon_aod)):
        for src, n, x in ((59, 3, xs[0]), (60, 10, xs[1]), (61, 6, xs[2]), (62, 10, xs[3])):
            t.append(lst(k, names[:n], x, ty, src, aod)); k += 1
        t.append(img(k, cn, xs[1] + cw, ty, aod)); k += 1
    t.append(lst(k, wdn, dx, dy, 52, 0)); k += 1
    dday_x = dx + wd[1].width + 2 * SD
    t.append(lst(k, ddn[:4], dday_x, dy, 70, 0)); k += 1
    t.append(lst(k, ddn, dday_x + ddig[0].width, dy, 71, 0)); k += 1
    # Full-screen rain that plays only when it rains: an AnimatedLayer of draw type SELECTED_ORDERED_RES (12)
    # whose frame set is picked by the weather type (53). Every set needs the same number of frames (the
    # band plays every set with set 0's count), so dry weather repeats one invisible pixel.
    sets = [rain_set if i in (5, 6) else [n_clear] * len(rain_set) for i in range(10)]
    unused_ordered = [(2, [(1, 0), (2, 0)]), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (8, 0)]
    sel = [(i + 1, nm) for i in range(10) for nm in sets[i]]
    sel += [(11, [(1, 0), (2, 0)]), (12, 110), (13, 53), (14, 1), (15, 0), (16, 0), (17, 0)]
    t.append((9, [(1, k), (2, 12), (3, unused_ordered), (4, sel)])); k += 1
    for i, (names, pos, iv) in enumerate(anim_names):      # animations on top of the scene layers
        t.append(animated(k + i, names, pos, iv))
    k += len(anim_names)
    # Night tint over the top sky band, picked by the hour (99: night hours -> tint). It is
    # in a later element, so it is drawn over the time element's animations: the drifting clouds.
    tint_el = [(1, 3), (2, 0),
               lst(0, patch_by_hour, 2 * pb_box[0], 2 * pb_box[1], 99, 0),   # hides the bobber at night/golden
               lst(1, [n for n, _, _ in wx_full], 0, 0, 53, 0),               # weather, over everything but the box
               lst(2, tint_by_hour, 0, 0, 99, 0)]

    layout = pb.enc([(1, bg), (1, t), (1, tint_el), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    if previews is None:            # laptop previews: one GIF per time of day
        rain_big = [up(fr) for fr in rain_frames(seed=21)]
        for mode in ('day', 'golden', 'night', 'night_rain', 'day_rain'):
            base = up(scenes[mode.split('_')[0]])
            if mode.startswith('night'):
                base.alpha_composite(up(moon_phases(scenes['night'])[1]), (2 * MOON_BOX[0], 2 * MOON_BOX[1]))
            if mode.endswith('rain'):
                base.alpha_composite(up(weather[5]))
            base.alpha_composite(box_big)
            frames = []
            for f in range(48):
                fr = base.copy()
                if mode.endswith('rain'):
                    fr.alpha_composite(rain_big[f % 5])
                if mode.startswith('night'):
                    for frames_, pos, _ in night_anims:
                        fr.alpha_composite(frames_[f % len(frames_)], pos)
                for frames_, pos, _ in anims + ([bobber] if mode.startswith('day') else []):
                    fr.alpha_composite(frames_[f % len(frames_)], pos)
                if mode.startswith('night'):
                    fr.alpha_composite(up(night_tint()))
                frames.append(fr.convert('RGB'))
            frames[0].save(os.path.join(out_dir, f'preview_{mode}.gif'), save_all=True,
                           append_images=frames[1:], duration=140, loop=0)
    return face


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    out = args[0] if args else ('build/meadow_life_periods' if PERIODS else 'build/meadow_life')
    build_stack.two_pass(build, None, out, TITLE)
