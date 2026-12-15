"""Focus Day: an ADHD-friendly routine face (design mockups).

Hour ring (time you have left this hour), day bar (where you are in the waking day), NOW block in big
coloured words, NEXT with its exact time, and cue chips (leave-house checklist, water, prayer, wind down).

python3 -I focus_day.py  -> designs/focus_day/mock_*.png and mockups.png
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 286, 482
BG = (8, 9, 12)
DIM = (92, 96, 108)
TXT = (232, 234, 240)
FB = os.path.join(HERE, 'fonts', 'SpaceGrotesk-Bold.ttf')
FM = os.path.join(HERE, 'fonts', 'SpaceGrotesk-Medium.ttf')

# block colours: calm, distinct, readable on black
COL = {
    'MORNING': (250, 208, 104), 'COMMUTE': (156, 166, 182), 'WORK': (104, 166, 250),
    'LUNCH': (112, 208, 146), 'HOME': (190, 148, 240), 'WIND DOWN': (150, 120, 210), 'SLEEP': (96, 108, 160),
    'WEEKEND': (244, 150, 110), 'EXERCISE': (250, 112, 112),
}
DAY_START, DAY_END = 7.0, 23.5
LEAVE_BY = 7 + 50 / 60                  # leave the house by 7:50 or be late          # waking day shown on the day bar
WEEKDAY = [  # (start hour, end hour, block, label)
    (7.0, LEAVE_BY, 'MORNING', 'MORNING'), (LEAVE_BY, 8.5, 'COMMUTE', 'COMMUTE'), (8.5, 13.0, 'WORK', 'WORK'),
    (13.0, 14.0, 'LUNCH', 'LUNCH · ZOHOR'), (14.0, 18.5, 'WORK', 'WORK'), (18.5, 19.0, 'COMMUTE', 'COMMUTE'),
    (19.0, 22.5, 'HOME', 'HOME · REST'), (22.5, 23.5, 'WIND DOWN', 'WIND DOWN'), (23.5, 24.0, 'SLEEP', 'SLEEP'),
]
# one honest line per hour: what actually helps at that moment
SAY_WEEKDAY = {
    7: "You don't need a perfect morning. Just get out the door.",
    8: "Ride safe. Five minutes late is better than not arriving.",
    9: "Start with the smallest task. Momentum comes after.",
    10: "Stuck? Do five minutes of it. That counts.",
    11: "Drifted off? Normal. Come back to one thing.",
    12: "Lunch soon. Finish the bit you're on, then stop.",
    13: "Eat properly. You're off the clock for an hour.",
    14: "Post-lunch slump is real. Pick one easy task.",
    15: "Not done yet is not the same as failing.",
    16: "Pray, then finish one thing before you leave.",
    17: "Write down where you stopped. Future you needs it.",
    18: "Close it off. The rest is tomorrow's problem.",
    19: "You got through the day. That's enough.",
    20: "Rest is part of the plan, not a reward you earn.",
    21: "Whatever's undone can wait. You're allowed to stop.",
    22: "Screens off soon. Sleep fixes more than scrolling.",
    23: "Sleep. Tomorrow starts fine from here.",
}
SAY_WEEKEND = {
    'FREE DAY': "No schedule today. That's the point.",
    'EXERCISE': "A short workout still counts. Just start.",
    'HOME · REST': "You moved today. Good. Rest now.",
    'WIND DOWN': "Screens off soon. Sleep fixes more than scrolling.",
}
CHECKLIST = [('charger', 'Charger'), ('earphones', 'Earphone'), ('wallet', 'Wallet'),
             ('phone', 'Phone'), ('helmet', 'Helmet'), ('key', 'Bike key')]
WEEKEND = [(7.0, 17.0, 'WEEKEND', 'FREE DAY'), (17.0, 19.0, 'EXERCISE', 'EXERCISE'),
           (19.0, 22.5, 'HOME', 'HOME · REST'), (22.5, 23.5, 'WIND DOWN', 'WIND DOWN'), (23.5, 24.0, 'SLEEP', 'SLEEP')]


def font(path, size):
    return ImageFont.truetype(path, size)


def centered(d, y, text, f, fill, x=W // 2):
    w = d.textlength(text, font=f)
    d.text((x - w / 2, y), text, font=f, fill=fill)


# ------------------------------------------------------------------ icons (simple, readable at 20 px)
def icon(d, kind, x, y, col):
    if kind == 'water':
        d.polygon([(x + 8, y + 1), (x + 2, y + 11), (x + 14, y + 11)], fill=col)
        d.ellipse((x + 2, y + 6, x + 14, y + 18), fill=col)
        d.ellipse((x + 5, y + 10, x + 7, y + 13), fill=BG)
    elif kind == 'pray':                                   # crescent and star
        d.ellipse((x + 1, y + 1, x + 17, y + 17), fill=col)
        d.ellipse((x + 6, y - 1, x + 20, y + 13), fill=CHIP)
    elif kind == 'key':
        d.ellipse((x + 1, y + 4, x + 10, y + 13), outline=col, width=3)
        d.line((x + 10, y + 9, x + 18, y + 9), fill=col, width=3)
        d.line((x + 15, y + 9, x + 15, y + 13), fill=col, width=2)
    elif kind == 'charger':                                # plug
        d.rounded_rectangle((x + 3, y + 5, x + 13, y + 13), radius=2, fill=col)
        d.line((x + 6, y + 1, x + 6, y + 5), fill=col, width=2)
        d.line((x + 10, y + 1, x + 10, y + 5), fill=col, width=2)
        d.line((x + 8, y + 13, x + 8, y + 18), fill=col, width=2)
    elif kind == 'earphones':
        d.arc((x + 1, y + 1, x + 15, y + 15), 180, 360, fill=col, width=2)
        d.rounded_rectangle((x, y + 8, x + 4, y + 16), radius=2, fill=col)
        d.rounded_rectangle((x + 12, y + 8, x + 16, y + 16), radius=2, fill=col)
    elif kind == 'wallet':
        d.rounded_rectangle((x + 1, y + 4, x + 16, y + 15), radius=2, fill=col)
        d.rectangle((x + 10, y + 8, x + 16, y + 11), fill=CHIP)
        d.point((x + 12, y + 9), fill=col)
    elif kind == 'phone':
        d.rounded_rectangle((x + 4, y + 1, x + 13, y + 17), radius=2, outline=col, width=2)
        d.line((x + 7, y + 14, x + 10, y + 14), fill=col)
    elif kind == 'helmet':
        d.chord((x, y + 2, x + 17, y + 19), 180, 360, fill=col)
        d.rectangle((x, y + 10, x + 17, y + 12), fill=col)
        d.rectangle((x + 9, y + 6, x + 16, y + 9), fill=CHIP)
    elif kind == 'clock':
        d.ellipse((x + 1, y + 1, x + 17, y + 17), outline=col, width=2)
        d.line((x + 9, y + 9, x + 9, y + 4), fill=col, width=2)
        d.line((x + 9, y + 9, x + 13, y + 11), fill=col, width=2)
    elif kind == 'moon':
        d.ellipse((x + 2, y + 1, x + 17, y + 16), fill=col)
        d.ellipse((x + 7, y - 2, x + 21, y + 12), fill=CHIP)
    elif kind == 'run':
        d.ellipse((x + 9, y, x + 14, y + 5), fill=col)
        d.line((x + 11, y + 6, x + 8, y + 12), fill=col, width=3)
        d.line((x + 8, y + 12, x + 13, y + 17), fill=col, width=3)
        d.line((x + 8, y + 12, x + 3, y + 17), fill=col, width=3)
        d.line((x + 4, y + 8, x + 14, y + 8), fill=col, width=2)


CHIP = (24, 26, 33)
AMBER, LATE = (250, 176, 72), (250, 96, 88)


def chip(d, x, y, w, kind, text, col, f):
    d.rounded_rectangle((x, y, x + w, y + 30), radius=10, fill=CHIP)
    icon(d, kind, x + 9, y + 6, col)
    d.text((x + 36, y + 6), text, font=f, fill=TXT)


def fmt(h):
    hh, mm = int(h), round((h - int(h)) * 60)
    suffix = 'AM' if hh < 12 else 'PM'
    return f'{(hh - 1) % 12 + 1}:{mm:02d} {suffix}'


def render(day, now, cues):
    """day: WEEKDAY/WEEKEND list, now: hour as float, cues: list of (icon, text, colour)."""
    im = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(im)
    cur = next(b for b in day if b[0] <= now < b[1])
    nxt = day[(day.index(cur) + 1) % len(day)]
    col = COL[cur[2]]

    # date line
    f_small = font(FM, 15)
    d.text((18, 14), 'WED 16 DEC' if day is WEEKDAY else 'SAT 19 DEC', font=f_small, fill=DIM)
    bt = '82%'
    d.text((W - 18 - d.textlength(bt, font=f_small), 14), bt, font=f_small, fill=DIM)

    # hour ring: what is left of this hour, emptying clockwise like a Time Timer
    cx, cy, r, wd = W // 2, 132, 84, 16
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(30, 32, 40), width=wd)
    left = 1 - (now % 1)
    start = -90 + (1 - left) * 360
    d.arc((cx - r, cy - r, cx + r, cy + r), start=start, end=270, fill=col, width=wd)
    hh, mm = int(now), round((now % 1) * 60)
    tstr = f'{(hh - 1) % 12 + 1}:{mm:02d}'
    centered(d, cy - 30, tstr, font(FB, 44), TXT)
    centered(d, cy + 24, f'{round(left * 60)} min left in hour', font(FM, 13), DIM)

    # day bar: blocks in colour, the past dimmed, a marker at now
    bx0, bx1, by = 20, W - 20, 240
    span = DAY_END - DAY_START

    def xof(h):
        return bx0 + (bx1 - bx0) * (h - DAY_START) / span
    for s, e, b, _ in day:
        if s >= DAY_END:
            continue
        c = COL[b]
        if e <= now:
            c = tuple(v // 3 for v in c)
        elif s < now:
            if xof(now) - xof(s) > 2:
                d.rounded_rectangle((xof(s) + 1, by, xof(now), by + 8), radius=3, fill=tuple(v // 3 for v in c))
            s = now
        if xof(e) - xof(s) > 3:
            d.rounded_rectangle((xof(s) + 1, by, xof(e) - 1, by + 8), radius=3, fill=c)
    mx = xof(now)
    d.polygon([(mx - 6, by - 9), (mx + 6, by - 9), (mx, by - 2)], fill=TXT)
    for h, lab in ((7, '7'), (12, '12'), (18, '6'), (23.5, '11:30')):
        x = xof(h)
        d.text((x - d.textlength(lab, font=font(FM, 11)) / 2, by + 12), lab, font=font(FM, 11), fill=DIM)

    # NOW
    late = day is WEEKDAY and 7 <= now < 8 and now >= LEAVE_BY
    soon = day is WEEKDAY and 7 + 40 / 60 <= now < LEAVE_BY
    d.text((20, 262), 'NOW', font=font(FM, 13), fill=DIM)
    label, lcol = (('GO NOW', LATE) if late else (cur[3], col))
    f_now = font(FB, 34 if len(label) < 12 else 27)
    d.text((20, 276), label, font=f_now, fill=lcol)
    # affirmation: one honest line, wrapped to two lines at most
    say = (("You're cutting it close. Helmet on, go.") if late else
           SAY_WEEKDAY.get(int(now)) if day is WEEKDAY else SAY_WEEKEND.get(cur[3], ''))
    f_say = font(FM, 14)
    words, lines, line = say.split(), [], ''
    for w_ in words:
        if d.textlength((line + ' ' + w_).strip(), font=f_say) > W - 40:
            lines.append(line)
            line = w_
        else:
            line = (line + ' ' + w_).strip()
    lines.append(line)
    for i, ln in enumerate(lines[:2]):
        d.text((20, 318 + 18 * i), ln, font=f_say, fill=(170, 174, 186))
    # NEXT (in the morning: the leave-by deadline)
    y_next = 362
    d.text((20, y_next + 3), 'NEXT', font=font(FM, 13), fill=DIM)
    if day is WEEKDAY and 7 <= now < LEAVE_BY:
        warn = soon
        d.text((66, y_next), 'Leave by', font=font(FB, 17), fill=AMBER if warn else COL['COMMUTE'])
        nt = '7:50 AM'
        d.text((W - 20 - d.textlength(nt, font=font(FB, 17)), y_next), nt, font=font(FB, 17), fill=AMBER if warn else TXT)
    else:
        d.text((66, y_next), f'{nxt[3].title()}', font=font(FB, 17), fill=COL[nxt[2]])
        nt = fmt(nxt[0])
        d.text((W - 20 - d.textlength(nt, font=font(FB, 17)), y_next), nt, font=font(FB, 17), fill=TXT)

    # cue chips; in the morning the leave-the-house checklist as a 3 x 2 grid
    y = 396
    if cues == 'checklist':
        cw_ = (W - 36 - 8) // 3
        for i, (kind, text) in enumerate(CHECKLIST):
            x = 18 + (i % 3) * (cw_ + 4)
            yy = y + (i // 3) * 36
            d.rounded_rectangle((x, yy, x + cw_, yy + 31), radius=9, fill=CHIP)
            icon(d, kind, x + 6, yy + 6, COL['MORNING'] if not late else LATE)
            d.text((x + 26, yy + 8), text, font=font(FM, 12 if len(text) < 8 else 11), fill=TXT)
    else:
        for kind, text, c in cues:
            chip(d, 18, y, W - 36, kind, text, c, font(FM, 15))
            y += 38
    return im


SCENES = [
    ('morning', WEEKDAY, 7 + 20 / 60, 'checklist'),
    ('leave_soon', WEEKDAY, 7 + 44 / 60, 'checklist'),
    ('late', WEEKDAY, 7 + 53 / 60, 'checklist'),
    ('work_water', WEEKDAY, 10 + 15 / 60, [('water', 'Drink a glass of water', (110, 190, 250))]),
    ('work_asar', WEEKDAY, 16 + 35 / 60, [('pray', 'Asar ~4:30 · pray now', (140, 220, 170))]),
    ('wind_down', WEEKDAY, 22 + 50 / 60, [('moon', 'Phone down · sleep 11:30', COL['WIND DOWN'])]),
    ('weekend', WEEKEND, 17 + 20 / 60, [('run', 'Exercise until 7:00', COL['EXERCISE']),
                                         ('water', 'Drink water after', (110, 190, 250))]),
]

if __name__ == '__main__':
    out = os.path.join(HERE, 'designs', 'focus_day')
    os.makedirs(out, exist_ok=True)
    shots = []
    for name, day, now, cues in SCENES:
        im = render(day, now, cues)
        im.save(os.path.join(out, f'mock_{name}.png'))
        shots.append(im)
    sheet = Image.new('RGB', (len(shots) * 298 - 12, H), 'white')
    for i, s in enumerate(shots):
        sheet.paste(s, (i * 298, 0))
    sheet.save(os.path.join(out, 'mockups.png'))
    print('wrote', os.path.join(out, 'mockups.png'))
