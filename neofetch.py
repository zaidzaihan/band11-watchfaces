"""Neofetch-style watch face for the Huawei Band 11 (286x482, HWHD14).

Arch logo on top, then a neofetch info block whose values are live data:
time (with seconds), weekday + date, steps, step-goal bar, heart rate, kcal, battery bar + percent.
Always-on: dim logo, user@host, time and date.

Usage: python3 -I neofetch.py [out_dir]
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_stack  # noqa: E402  (packaging + two-pass preview helpers)
import hwface  # noqa: E402
import pb  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 286, 482
TITLE = 'Neofetch'
FONT = '/usr/share/fonts/TTF/JetBrainsMonoNL-Medium.ttf'
FONT_BOLD = '/usr/share/fonts/TTF/JetBrainsMonoNL-Bold.ttf'

BLUE = (23, 147, 209, 255)        # Arch blue: logo and keys
VAL = (222, 222, 222, 255)        # values
GREY = (110, 110, 118, 255)       # separator, empty bar cells
RED = (230, 80, 80, 255)
AOD_BLUE = (14, 80, 116, 255)
AOD_VAL = (120, 120, 126, 255)
BLOCKS = [(204, 36, 29), (152, 151, 26), (215, 153, 33), (23, 147, 209),
          (177, 98, 134), (104, 157, 106), (168, 153, 132), (235, 219, 178)]

LOGO = [r"      /\      ",
        r"     /  \     ",
        r"    /\   \    ",
        r"   /      \   ",
        r"  /   ,,   \  ",
        r" /   |  |  -\ ",
        r"/_-''    ''-_\ "]

SIZE, LOGO_SIZE = 15, 17
LH = 19                            # line height of the info block
X0 = 20                            # left margin of the info block
WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']   # code 52: index 1 = Monday

SRC = dict(h10=59, h1=60, m10=61, m1=62, s10=63, s1=64, d10=70, d1=71, mo10=41, mo1=42,
           wd=52, steps=0, kcal=1, hr=2, bat_pct=9, bat_level=54, goal=68)
APP = dict(steps=10, hr=11, kcal=12, bat=17)


class Mono:
    def __init__(self, path, size):
        self.font = ImageFont.truetype(path, size)
        self.adv = round(self.font.getlength('0'))
        asc, desc = self.font.getmetrics()
        self.asc, self.h = asc, asc + desc

    def draw(self, canvas, x, y, text, color):
        """Draw text with its top-left cell corner at (x, y), one char per cell."""
        d = ImageDraw.Draw(canvas)
        for i, ch in enumerate(text):
            if ch != ' ':
                d.text((x + i * self.adv, y + self.asc), ch, font=self.font, fill=color, anchor='ls')

    def img(self, text, color):
        im = Image.new('RGBA', (self.adv * len(text), self.h), (0, 0, 0, 0))
        self.draw(im, 0, 0, text, color)
        return im


def build(font_dir, out_dir, previews=None):
    m = Mono(FONT, SIZE)
    mb = Mono(FONT_BOLD, SIZE)
    lg = Mono(FONT_BOLD, LOGO_SIZE)
    user = f'{getpass.getuser()}@band11'

    def col(c):
        return X0 + c * m.adv

    # ---- vertical layout ----
    logo_w = lg.adv * max(len(r) for r in LOGO)
    logo_x = (W - logo_w) // 2
    logo_y = 26
    y = logo_y + len(LOGO) * (lg.h - 4) + 12
    rows = {}
    for name in ('user', 'sep', 'os', 'host', 'time', 'date', 'steps', 'goal', 'hr', 'kcal', 'bat'):
        rows[name] = y
        y += LH
    rows['blocks'] = y + 6
    rows['prompt'] = rows['blocks'] + LH + 4

    # ---- static base (normal) and AOD base ----
    base = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    aod = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for i, r in enumerate(LOGO):
        lg.draw(base, logo_x, logo_y + i * (lg.h - 4), r, BLUE)
        lg.draw(aod, logo_x, logo_y + i * (lg.h - 4), r, AOD_BLUE)
    u, h = user.split('@')
    for canvas, c1, c2 in ((base, BLUE, VAL), (aod, AOD_BLUE, AOD_VAL)):
        mb.draw(canvas, col(0), rows['user'], u, c1)
        mb.draw(canvas, col(len(u)), rows['user'], '@', c2)
        mb.draw(canvas, col(len(u) + 1), rows['user'], h, c1)
    m.draw(base, col(0), rows['sep'], '-' * len(user), GREY)

    keys = {'os': 'OS:', 'host': 'Host:', 'time': 'Time:', 'date': 'Date:', 'steps': 'Steps:',
            'goal': 'Goal:', 'hr': 'Heart:', 'kcal': 'Kcal:', 'bat': 'Battery:'}
    for k, label in keys.items():
        mb.draw(base, col(0), rows[k], label, BLUE)
    VC = 9                                   # value column, after "Battery: "
    m.draw(base, col(VC), rows['os'], 'HarmonyOS 6.0', VAL)
    mb.draw(base, col(0), rows['prompt'], '~', BLUE)
    mb.draw(base, col(2), rows['prompt'], '$', VAL)
    m.draw(base, col(VC), rows['host'], 'HUAWEI Band 11', VAL)
    m.draw(base, col(VC + 2), rows['time'], ':', VAL)
    m.draw(base, col(VC + 5), rows['time'], ':', VAL)
    m.draw(base, col(VC + 6), rows['date'], '/', VAL)
    m.draw(base, col(VC + 4), rows['hr'], 'bpm', GREY)
    m.draw(base, col(VC + 16), rows['bat'], '%', GREY)
    # AOD: time and date only
    mb.draw(aod, col(0), rows['time'], 'Time:', AOD_BLUE)
    mb.draw(aod, col(0), rows['date'], 'Date:', AOD_BLUE)
    m.draw(aod, col(VC + 2), rows['time'], ':', AOD_VAL)
    m.draw(aod, col(VC + 6), rows['date'], '/', AOD_VAL)
    # colour blocks
    d = ImageDraw.Draw(base)
    bw = m.adv * 3
    bx0 = (W - bw * len(BLOCKS)) // 2
    for i, c in enumerate(BLOCKS):
        d.rectangle((bx0 + i * bw, rows['blocks'], bx0 + (i + 1) * bw - 1, rows['blocks'] + LH - 6), fill=c + (255,))

    def crop(im):
        bb = im.getbbox()
        return im.crop(bb), bb[:2]
    base_im, base_pos = crop(base)
    aod_im, aod_pos = crop(aod)

    # ---- image table ----
    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank.resize(build_stack.THUMB))   # 001 picker thumbnail
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))
    n_prev = add(previews['full'] if previews else blank)
    n_base = add(base_im)
    n_aod = add(aod_im)

    def digits(mono, color):
        return [add(mono.img(str(i), color)) for i in range(10)]
    dig, dig_aod = digits(m, VAL), digits(m, AOD_VAL)
    wd = [add(m.img(w, VAL)) for w in WEEKDAYS]
    wd_aod = [add(m.img(w, AOD_VAL)) for w in WEEKDAYS]

    def bar(n, low=False):
        im = Image.new('RGBA', (m.adv * 12, m.h), (0, 0, 0, 0))
        m.draw(im, 0, 0, '[', GREY)
        m.draw(im, m.adv, 0, '#' * n, RED if low else VAL)
        m.draw(im, m.adv * (1 + n), 0, '-' * (10 - n), GREY)
        m.draw(im, m.adv * 11, 0, ']', GREY)
        return im
    goal_bars = [add(bar(n)) for n in range(11)]
    cur_im = Image.new('RGBA', (m.adv, m.h), (0, 0, 0, 0))
    ImageDraw.Draw(cur_im).rectangle((0, 2, m.adv - 2, m.h - 3), fill=VAL)
    n_cur = add(cur_im)
    n_nocur = add(Image.new('RGBA', (m.adv, m.h), (0, 0, 0, 0)))
    bat_bars = [add(bar(n, low=n <= 2)) for n in range(11)]

    # ---- layout elements ----
    def img_el(i, name, x, y, aod_flag):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod_flag)])])

    def list_el(i, names, x, y, src, aod_flag):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod_flag)])])

    def num(i, x, y, src, align=0):
        return [(1, i), (2, 3), (6, [*[(1, n) for n in dig], (2, b''), (3, [(1, x), (2, y)]),
                                     (4, align), (5, src), (6, b''), (7, 0), (8, 0), (13, 0)])]

    def lst(i, names, x, y, src):
        return [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, 0)])]

    bg = [(1, 0), (2, 0), (4, n_prev),
          img_el(0, n_black, 0, 0, 0),
          img_el(1, n_base, *base_pos, 0),
          img_el(2, n_aod, *aod_pos, 1)]
    cur_xy = (col(4), rows['prompt'])
    if CURSOR == 'anim':
        # Element.animatedlayers (9) = AnimatedLayer, per Theme Studio's template_watch2.proto:
        #   1 index, 2 draw_type (11 = ORDERED_RES), 3 OrderedRes, 4 SelectedOrderedRes (required even if unused).
        # OrderedRes: 1 frames (max 48), 2 position, 3 interval ms, 4 value_type, 5 mode (1 = LOOP),
        #   6 click_start, 7 minute_change_start, 8 start_delay -- all required.
        # Theme Studio fills the unused SelectedOrderedRes with zeros/false, as done here.
        ordered = [(1, n_cur), (1, n_nocur), (2, [(1, cur_xy[0]), (2, cur_xy[1])]),
                   (3, 500), (4, 100), (5, 1), (6, 0), (7, 0), (8, 0)]
        unused = [(11, [(1, 0), (2, 0)]), (12, 0), (13, 0), (14, 0), (15, 0), (16, 0), (17, 0)]
        bg.append((9, [(1, 3), (2, 11), (3, ordered), (4, unused)]))

    time_layer = [(1, 1), (2, 0), (4, b'')]
    k = 0
    for aod_flag, dg in ((0, dig), (1, dig_aod)):
        parts = [('h10', 3, 0), ('h1', 10, 1), ('m10', 6, 3), ('m1', 10, 4)]
        if not aod_flag:
            parts += [('s10', 6, 6), ('s1', 10, 7)]
        for src, n, c in parts:
            time_layer.append(list_el(k, dg[:n], col(VC + c), rows['time'], SRC[src], aod_flag))
            k += 1

    if CURSOR == 'seconds':
        # blink by second parity: image list on seconds-ones (code 64), cursor on even seconds
        time_layer.append(list_el(k, [n_cur, n_nocur] * 5, *cur_xy, SRC['s1'], 0))
        k += 1

    date_layer = [(1, 2), (2, 0), (4, b'')]
    k = 0
    for aod_flag, dg, wdn in ((0, dig, wd), (1, dig_aod, wd_aod)):
        date_layer.append(list_el(k, wdn, col(VC), rows['date'], SRC['wd'], aod_flag))
        k += 1
        for src, n, c in (('d10', 4, 4), ('d1', 10, 5), ('mo10', 2, 7), ('mo1', 10, 8)):
            date_layer.append(list_el(k, dg[:n], col(VC + c), rows['date'], SRC[src], aod_flag))
            k += 1

    def box(row, c0=VC, c1=VC + 16):
        return [(1, col(c0)), (2, rows[row] - 2), (3, col(c1) - col(c0)), (4, LH)]

    widgets = [(1, 3), (2, 0),
               (8, [(1, 0), (2, 0), (5, box('steps')),
                    (6, num(0, col(VC), rows['steps'], SRC['steps'])), (8, APP['steps'])]),
               (8, [(1, 1), (2, 0), (5, box('goal')),
                    (6, lst(0, goal_bars, col(VC), rows['goal'], SRC['goal'])), (8, APP['steps'])]),
               # heart rate right-aligned so "bpm" stays put
               (8, [(1, 2), (2, 0), (5, box('hr')),
                    (6, num(0, col(VC + 3), rows['hr'], SRC['hr'], align=2)), (8, APP['hr'])]),
               (8, [(1, 3), (2, 0), (5, box('kcal')),
                    (6, num(0, col(VC), rows['kcal'], SRC['kcal'])), (8, APP['kcal'])]),
               (8, [(1, 4), (2, 0), (5, box('bat', VC, VC + 17)),
                    (6, lst(0, bat_bars, col(VC), rows['bat'], SRC['bat_level'])),
                    (6, num(1, col(VC + 16), rows['bat'], SRC['bat_pct'], align=2)), (8, APP['bat'])])]

    layout = pb.enc([(1, bg), (1, widgets), (1, date_layer), (1, time_layer),
                     (2, TITLE), (3, 'Unnamed')])
    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


CURSOR = 'seconds'

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else 'build/neofetch_anim' if '--anim' in sys.argv else 'build/neofetch'
    if '--anim' in sys.argv:
        CURSOR, TITLE = 'anim', 'Neofetch Animated'
    build_stack.two_pass(build, None, out, TITLE)
