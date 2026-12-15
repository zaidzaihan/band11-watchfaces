"""Focus Day watch face (build). Design and mockups: focus_day.py.

  hour ring     progress arc on code 153 (% of the hour) darkens the passed part of a coloured ring
  time          12 h digits (59-62) inside the ring; tap the face for a calm pulse (tap-started animation)
  day bar       weekday/weekend bar (list on 52), passed part dimmed by a progress line on 151 (% of day)
  NOW / NEXT    stacked single-value layers on 99, 59, 60, 50, 61 (routine_logic.solve), black boxes
  affirmation   one honest line per 2-hour period
  cues          leave-the-house checklist (amber from 7:40, red at 7:50), water, Asar, phone down
  weekend       a panel over the routine area on Saturday and Sunday (list on 52)
  AOD           time only, dim

Code 99 is read as twelve 2-hour periods (Huawei: DATA_LUNAR_TWELVE_HOURS); --hour99 builds for the
plain 24 h hour instead.

Usage: python3 -I focus_day_face.py [out_dir] [--hour99]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_stack  # noqa: E402
import hwface  # noqa: E402
import pb  # noqa: E402
import routine_logic as R  # noqa: E402
from focus_day import (W, H, BG, DIM, TXT, FB, FM, COL, CHECKLIST, CHIP, AMBER, LATE,  # noqa: E402
                       font, icon, chip)
from PIL import Image, ImageDraw  # noqa: E402

TITLE = 'Focus Day'
WORLD = ('hour',) if '--hour99' in sys.argv else ('periods',)

# ------------------------------------------------------------------ the routine (weekday)
NOW = {**{h: 'SLEEP' for h in range(0, 7)}, 7: 'MORNING', 8: 'COMMUTE', **{h: 'WORK' for h in range(9, 13)},
       13: 'LUNCH · ZOHOR', **{h: 'WORK' for h in range(14, 19)}, 19: 'HOME · REST', 20: 'HOME · REST',
       21: 'HOME · REST', 22: 'WIND DOWN', 23: 'WIND DOWN'}
NOW_COL = {'SLEEP': COL['SLEEP'], 'MORNING': COL['MORNING'], 'COMMUTE': COL['COMMUTE'], 'WORK': COL['WORK'],
           'LUNCH · ZOHOR': COL['LUNCH'], 'HOME · REST': COL['HOME'], 'WIND DOWN': COL['WIND DOWN']}
NEXT = {**{h: ('Wake up', '7:00 AM') for h in range(0, 7)}, 8: ('Work', '8:30 AM'),
        **{h: ('Lunch · Zohor', '1:00 PM') for h in range(9, 13)}, 13: ('Work', '2:00 PM'),
        **{h: ('Home', '6:30 PM') for h in range(14, 19)}, **{h: ('Wind down', '10:30 PM') for h in range(19, 22)},
        22: ('Sleep', '11:30 PM'), 23: ('Wake up', '7:00 AM')}   # 23 shares code 99 with 00 (one 2 h period)
NEXT_COL = {'Wake up': COL['MORNING'], 'Work': COL['WORK'], 'Lunch · Zohor': COL['LUNCH'], 'Home': COL['HOME'],
            'Wind down': COL['WIND DOWN'], 'Sleep': COL['SLEEP']}
# one honest line per 2-hour period (0 = 23:00-00:59, 4 = 07:00-08:59, ...)
SAY = ["Sleep. Tomorrow starts fine from here.",
       "Still awake? Phone down, lights off. That's enough.",
       "Still awake? Phone down, lights off. That's enough.",
       "Still early. Rest a bit more if you can.",
       "You don't need a perfect morning. Just get out the door.",
       "Start with the smallest task. Momentum comes after.",
       "Drifted off? Normal. Come back to one thing.",
       "Eat properly, then pick one easy task.",
       "Not done yet is not the same as failing.",
       "Write down where you stopped. Then go home.",
       "You got through the day. That's enough.",
       "Rest is part of the plan. Screens off by 11."]
CUES = {10: ('water', 'Drink a glass of water', (110, 190, 250)), 12: ('water', 'Drink water before lunch', (110, 190, 250)),
        15: ('water', 'Drink a glass of water', (110, 190, 250)), 16: ('pray', 'Asar ~4:30 · pray, then finish', (140, 220, 170)),
        22: ('moon', 'Phone down · sleep 11:30', COL['WIND DOWN'])}


def now_t(h, m):
    return NOW[h]


def next_t(h, m):
    if h == 7:
        return 'go' if m >= 50 else 'soon' if m >= 40 else 'leave'
    return NEXT[h]


def say_t(h, m):
    return ((h + 1) % 24) // 2


def cue_t(h, m):
    if h == 7:
        return 'list-red' if m >= 50 else 'list-amber' if m >= 40 else 'list'
    return CUES.get(h, '-')


# ------------------------------------------------------------------ layout (y positions on the 286 x 482 screen)
RING_C, RING_R, RING_W = (143, 128), 84, 16
BAR = (20, 236, 266, 244)
Y_NOW, H_NOW = 262, 48
Y_SAY, H_SAY = 312, 40
Y_NEXT, H_NEXT = 356, 26
Y_CUE, H_CUE = 390, 76
RING_COL = (150, 196, 250)


def box(h):
    return Image.new('RGBA', (W, h), (0, 0, 0, 255))


def img_now(label):
    im = box(H_NOW)
    d = ImageDraw.Draw(im)
    d.text((20, 0), 'NOW', font=font(FM, 13), fill=DIM)
    d.text((20, 14), label, font=font(FB, 30 if len(label) < 11 else 26), fill=NOW_COL[label])
    return im


def img_say(i):
    im = box(H_SAY)
    d = ImageDraw.Draw(im)
    f = font(FM, 14)
    lines, line = [], ''
    for w_ in SAY[i].split():
        if d.textlength((line + ' ' + w_).strip(), font=f) > W - 40:
            lines.append(line)
            line = w_
        else:
            line = (line + ' ' + w_).strip()
    lines.append(line)
    for j, ln in enumerate(lines[:2]):
        d.text((20, 2 + 18 * j), ln, font=f, fill=(170, 174, 186))
    return im


def img_next(v):
    im = box(H_NEXT)
    d = ImageDraw.Draw(im)
    fb = font(FB, 17)
    d.text((20, 5), 'NEXT', font=font(FM, 13), fill=DIM)
    if v in ('leave', 'soon', 'go'):
        label, t, c = {'leave': ('Leave by', '7:50 AM', COL['COMMUTE']), 'soon': ('Leave by', '7:50 AM', AMBER),
                       'go': ('GO NOW · or be late', '', LATE)}[v]
        tc = c if v != 'leave' else TXT
    else:
        label, t = v
        c, tc = NEXT_COL[label], TXT
    d.text((66, 2), label, font=fb, fill=c)
    if t:
        d.text((W - 20 - d.textlength(t, font=fb), 2), t, font=fb, fill=tc)
    return im


def img_cue(v):
    im = box(H_CUE)
    d = ImageDraw.Draw(im)
    if v == '-':
        return im
    if isinstance(v, str) and v.startswith('list'):
        col = {'list': COL['MORNING'], 'list-amber': AMBER, 'list-red': LATE}[v]
        cw = (W - 36 - 8) // 3
        for i, (kind, text) in enumerate(CHECKLIST):
            x, y = 18 + (i % 3) * (cw + 4), 4 + (i // 3) * 36
            d.rounded_rectangle((x, y, x + cw, y + 31), radius=9, fill=CHIP)
            icon(d, kind, x + 6, y + 6, col)
            d.text((x + 26, y + 8), text, font=font(FM, 12 if len(text) < 8 else 11), fill=TXT)
        return im
    kind, text, c = v
    chip(d, 18, 6, W - 36, kind, text, c, font(FM, 15))
    return im


def img_weekend():
    im = box(H - Y_NOW)
    d = ImageDraw.Draw(im)
    d.text((20, 0), 'TODAY', font=font(FM, 13), fill=DIM)
    d.text((20, 14), 'WEEKEND', font=font(FB, 30), fill=COL['WEEKEND'])
    d.text((20, 52), "No schedule today. That's the point.", font=font(FM, 14), fill=(170, 174, 186))
    y = 92
    for kind, text, c in (('run', 'Exercise · 5 to 7 PM', COL['EXERCISE']),
                          ('moon', 'Sleep · 11:30 PM', COL['WIND DOWN'])):
        chip(d, 18, y, W - 36, kind, text, c, font(FM, 15))
        y += 38
    return im


def day_bar(weekend):
    """0-24 h bar, blocks in colour (sleep dark), with a few hour marks under it."""
    x0, y0, x1, y1 = BAR
    im = Image.new('RGBA', (x1 - x0, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    blocks = ([(0, 7, (40, 44, 60)), (7, 17, COL['WEEKEND']), (17, 19, COL['EXERCISE']), (19, 22.5, COL['HOME']),
               (22.5, 23.5, COL['WIND DOWN']), (23.5, 24, (40, 44, 60))] if weekend else
              [(0, 7, (40, 44, 60)), (7, 7 + 50 / 60, COL['MORNING']), (7 + 50 / 60, 8.5, COL['COMMUTE']),
               (8.5, 13, COL['WORK']), (13, 14, COL['LUNCH']), (14, 18.5, COL['WORK']), (18.5, 19, COL['COMMUTE']),
               (19, 22.5, COL['HOME']), (22.5, 23.5, COL['WIND DOWN']), (23.5, 24, (40, 44, 60))])
    wd = x1 - x0
    for s, e, c in blocks:
        a, b = round(wd * s / 24), round(wd * e / 24)
        if b - a >= 2:
            d.rounded_rectangle((a + 1, 0, b - 1, y1 - y0), radius=3, fill=c + (255,))
    f = font(FM, 11)
    for hh, lab in ((6, '6a'), (12, '12'), (18, '6p')):
        x = wd * hh / 24
        d.text((x - d.textlength(lab, font=f) / 2, 11), lab, font=f, fill=DIM + (255,))
    return im


# ------------------------------------------------------------------ build
def build(font_dir, out_dir, previews=None):
    images, seen = [], {}

    def add(im):
        key = (im.size, im.tobytes())
        if key not in seen:
            images.append(im)
            seen[key] = f'{len(images):03d}'
        return seen[key]

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)
    n_none = add(Image.new('RGBA', (1, 1), (0, 0, 0, 0)))

    def img(i, name, x, y, aod=0):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod)])])

    def lst(i, names, x, y, src, aod=0):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod)])])

    def rect(x, y, w, h):
        return [(1, x), (2, y), (3, w), (4, h)]

    t = [(1, 1), (2, 0), (4, b'')]
    k = 0

    def push(layer):
        nonlocal k
        t.append(layer(k))
        k += 1

    # hour ring: coloured ring, then an arc on 153 in the track colour covers the passed part
    cx, cy = RING_C
    ring_box = (cx - RING_R - RING_W // 2, cy - RING_R - RING_W // 2)
    size = 2 * RING_R + RING_W + 1

    def ring_img(col):
        im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((RING_W // 2, RING_W // 2, size - 1 - RING_W // 2, size - 1 - RING_W // 2),
                                   outline=col + (255,), width=RING_W)
        return im
    n_ring = add(ring_img(RING_COL))
    n_track = add(ring_img((30, 32, 40)))
    push(lambda i: img(i, n_ring, *ring_box))
    push(lambda i: (5, [(1, i), (2, 7), (10, [(1, n_track), (2, rect(*ring_box, size, size)), (3, [(1, cx), (2, cy)]),
                                             (4, RING_R), (5, RING_W), (6, 0), (7, 360), (8, 153)])]))

    # time: 12 h digits, fixed-width slots, centred in the ring; AOD copies dim
    fd = font(FB, 46)
    dw = max(int(ImageDraw.Draw(blank).textlength(str(n), font=fd)) for n in range(10))

    def digit(ch, col):
        im = Image.new('RGBA', (dw, 52), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.text(((dw - dd.textlength(ch, font=fd)) / 2, -4), ch, font=fd, fill=col + (255,))
        return im
    colon_w = 14
    total = 4 * dw + colon_w
    tx, ty = cx - total // 2, cy - 30
    for aod, col in ((0, TXT), (1, (150, 152, 160))):
        dn = [add(digit(str(n), col)) for n in range(10)]
        tens = [n_none, dn[1]]
        cim = Image.new('RGBA', (colon_w, 52), (0, 0, 0, 0))
        ImageDraw.Draw(cim).text((2, -6), ':', font=fd, fill=col + (255,))
        n_col = add(cim)
        for src, names, x in ((59, tens, tx), (60, dn, tx + dw), (61, dn[:6], tx + 2 * dw + colon_w), (62, dn, tx + 3 * dw + colon_w)):
            push(lambda i, names=names, x=x, src=src, aod=aod: lst(i, names, x, ty, src, aod))
        push(lambda i, n_col=n_col, aod=aod: img(i, n_col, tx + 2 * dw, ty, aod))
    n_hour_lbl = add(_label('this hour', font(FM, 12), DIM))
    push(lambda i: img(i, n_hour_lbl, cx - 26, cy + 28))

    # date: weekday + day of month, top left
    fsm = font(FM, 15)
    wd_names = ['', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
    n_wd = [add(_label(w_ or ' ', fsm, DIM)) for w_ in wd_names]
    push(lambda i: lst(i, n_wd, 18, 12, 52))
    dsm = [add(_label(str(n), fsm, DIM)) for n in range(10)]
    push(lambda i: lst(i, [n_none] + dsm[1:4], 60, 12, 70))
    push(lambda i: lst(i, dsm, 69, 12, 71))

    # day bar (weekday or weekend by 52) and the dim "passed" overlay on 151 (% of the day)
    n_bar_wd, n_bar_we = add(day_bar(False)), add(day_bar(True))
    push(lambda i: lst(i, [n_bar_wd] * 6 + [n_bar_we] * 2, BAR[0], BAR[1], 52))
    n_past = add(Image.new('RGBA', (BAR[2] - BAR[0], BAR[3] - BAR[1]), (0, 0, 0, 170)))
    push(lambda i: (5, [(1, i), (2, 6), (9, [(1, n_past), (2, rect(BAR[0], BAR[1], BAR[2] - BAR[0], BAR[3] - BAR[1])),
                                            (3, 151), (8, 0)])]))

    # routine areas: each a stack of single-value layers on black (bottom layer first)
    for target, render_, y in ((now_t, img_now, Y_NOW), (say_t, img_say, Y_SAY), (next_t, img_next, Y_NEXT),
                               (cue_t, img_cue, Y_CUE)):
        rules = R.solve(target, worlds=WORLD)
        R.check(rules, target, worlds=WORLD)
        cache = {}
        for code, good in reversed(rules):
            names = []
            for v in R.VALUES[code]:
                if v in good:
                    lab = good[v]
                    key = repr(lab)
                    if key not in cache:
                        cache[key] = add(render_(lab))
                    names.append(cache[key])
                else:
                    names.append(n_none)
            push(lambda i, names=names, code=code, y=y: lst(i, names, 0, y, code))

    # tap: a calm pulse from the ring (tap-started, plays once)
    pulse = []
    for f in range(8):
        im = Image.new('RGBA', (size + 40, size + 40), (0, 0, 0, 0))
        r = RING_R + 4 + 3 * f
        c = (size + 40) // 2
        ImageDraw.Draw(im).ellipse((c - r, c - r, c + r, c + r), outline=RING_COL + (max(0, 200 - 25 * f),), width=3)
        pulse.append(add(im))
    ordered = [*[(1, n) for n in pulse], (2, [(1, ring_box[0] - 20), (2, ring_box[1] - 20)]), (3, 70), (4, 100),
               (5, 0), (6, 1), (7, 0), (8, 0)]
    unused = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
    t.append((9, [(1, k), (2, 11), (3, ordered), (4, unused)]))

    bg = [(1, 0), (2, 0), (4, n_prev), img(0, n_black, 0, 0)]
    n_we = add(img_weekend())
    weekend_el = [(1, 3), (2, 0), lst(0, [n_none] * 6 + [n_we, n_we], 0, Y_NOW, 52)]
    layout = pb.enc([(1, bg), (1, t), (1, weekend_el), (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


def _label(text, f, col):
    w = int(ImageDraw.Draw(Image.new('RGBA', (1, 1))).textlength(text, font=f)) + 2
    im = Image.new('RGBA', (max(w, 1), f.size + 6), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), text, font=f, fill=col + (255,))
    return im


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else ('build/focus_day_hour99' if '--hour99' in sys.argv else 'build/focus_day')
    build_stack.two_pass(build, None, out, TITLE)
