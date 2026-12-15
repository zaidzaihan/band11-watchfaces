"""Build the "Stack Mint" watchface (.hwt) for the Huawei Watch Fit 3 (408x480) from scratch.

Centered column: time (HH:MM), huge step count, date DD/MM, tiny battery icon + percent.
Usage: build_stack.py <font_dir> <out_dir> [--aod-slot]
  --aod-slot builds "Stack Mint AOD": the always-on view is picked on the watch from a customisable slot.
"""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hwface  # noqa: E402
import pb  # noqa: E402
import simulate  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402

W, H = 286, 482
THUMB = (172, 290)   # picker thumbnail, ~0.6 of screen like other models
CX = W // 2
TITLE = 'Stack Mint B11'

MINT = (94, 242, 184, 255)
TIME = (226, 228, 232, 255)
DATE = (141, 141, 147, 255)
DIM = (112, 112, 118, 255)       # AOD
BAT_EDGE = (141, 141, 147, 255)
AOD_GREEN = (46, 122, 92, 255)   # dim green outline for always-on (green is the cheapest subpixel)
MARK = (90, 90, 96, 255)         # small label naming the selected always-on option

# always-on options offered in the customisable slot: (id, label, time size, with date, app id).
# The watch's customise list names and icons each option by its app id (Stack Lab 3), so each option
# gets a different one; the name shown is in the comment.
AOD_OPTIONS = [(0, 'off', 0, False, 17),        # "Battery"
               (1, 'S', 48, False, 11),         # "Heart rate value"
               (2, 'M', 66, False, 12),         # "Move"
               (3, 'L', 90, False, 44),         # "Moon phase"
               (4, 'S + date', 48, True, 40),   # "SpO2"
               (5, 'M + date', 66, True, 10),   # "Steps"
               (6, 'L + date', 90, True, 0)]    # "1.0.93", no icon
AOD_DEFAULT = 2

# data source codes (see docs): time digits, date digits, steps, battery
SRC = dict(h10=59, h1=60, m10=61, m1=62, d10=70, d1=71, mo10=41, mo1=42,
           steps=0, bat_level=54, bat_pct=9)
APP_STEPS, APP_BATTERY = 10, 17


class Glyphs:
    """Digit set: every digit drawn centred in one fixed cell so numbers line up."""

    def __init__(self, font, color, gap, outline=0):
        """outline > 0 draws only a ring of that width around each glyph (nothing filled)."""
        self.font, self.color, self.outline = font, color, outline
        boxes = [font.getbbox(str(d), anchor='ls', stroke_width=outline) for d in range(10)]
        self.top = min(b[1] for b in boxes)                    # most negative = tallest
        self.ink_w = max(b[2] - b[0] for b in boxes)
        self.cell = self.ink_w + gap
        self.h = -self.top + 1 + outline

    def char(self, ch, width=None):
        b = self.font.getbbox(ch, anchor='ls', stroke_width=self.outline)
        w = width or (b[2] - b[0])
        x = (w - (b[2] - b[0])) / 2 - b[0]
        if not self.outline:
            im = Image.new('RGBA', (w, self.h), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((x, -self.top), ch, font=self.font, fill=self.color, anchor='ls')
            return im
        outer = Image.new('L', (w, self.h), 0)
        inner = Image.new('L', (w, self.h), 0)
        ImageDraw.Draw(outer).text((x, -self.top), ch, font=self.font, fill=255, anchor='ls',
                                   stroke_width=self.outline, stroke_fill=255)
        ImageDraw.Draw(inner).text((x, -self.top), ch, font=self.font, fill=255, anchor='ls')
        ring = ImageChops.subtract(outer, inner)
        im = Image.new('RGBA', (w, self.h), self.color[:3] + (0,))
        im.putalpha(ring)
        return im

    def digits(self):
        return [self.char(str(d), self.cell) for d in range(10)]


def battery_icons(w=26, h=13, fill=MINT):
    out = []
    for lvl in range(11):
        im = Image.new('RGBA', (w + 3, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=3, outline=BAT_EDGE, width=2)
        d.rectangle((w, h // 2 - 3, w + 2, h // 2 + 2), fill=BAT_EDGE)
        inner = w - 8
        fw = round(inner * lvl / 10)
        if fw:
            col = fill if lvl > 2 else (255, 122, 107, 255)       # low battery turns coral
            d.rounded_rectangle((4, 4, 4 + fw - 1, h - 5), radius=1, fill=col)
        out.append(im)
    return out


def build(font_dir, out_dir, previews=None, aod_slot=False, title=TITLE):
    """aod_slot=False: fixed dim grey always-on time and date.
    aod_slot=True: the always-on view comes from a customisable slot whose options are green outline clocks."""
    bold = os.path.join(font_dir, 'SpaceGrotesk-Bold.ttf')
    med = os.path.join(font_dir, 'SpaceGrotesk-Medium.ttf')

    # steps: biggest size where 5 digits (up to 99,999) still fit in 392 px
    size = 200
    while True:
        g = Glyphs(ImageFont.truetype(bold, size), MINT, gap=round(size * 0.05))
        if g.cell * 5 <= W - 24:
            break
        size -= 1
    steps = g
    tm = Glyphs(ImageFont.truetype(med, 58), TIME, gap=5)
    tm_aod = Glyphs(ImageFont.truetype(med, 58), DIM, gap=5)
    dt = Glyphs(ImageFont.truetype(med, 34), DATE, gap=3)
    dt_aod = Glyphs(ImageFont.truetype(med, 34), DIM, gap=3)
    bp = Glyphs(ImageFont.truetype(med, 21), DATE, gap=1)
    bat = battery_icons()

    # vertical rhythm
    gap1, gap2, gap3 = 30, 34, 22
    block = tm.h + gap1 + steps.h + gap2 + dt.h + gap3 + bat[0].height
    y_time = (H - block) // 2 - 4
    y_steps = y_time + tm.h + gap1
    y_date = y_steps + steps.h + gap2
    y_bat = y_date + dt.h + gap3

    # time row: [h10][h1] : [m10][m1]
    colon = tm.char(':')
    colon_w = colon.width + 14
    time_w = 4 * tm.cell + colon_w
    x0 = CX - time_w // 2
    xt = [x0, x0 + tm.cell, x0 + 2 * tm.cell + colon_w, x0 + 3 * tm.cell + colon_w]
    colon_pos = (x0 + 2 * tm.cell + 7, y_time)

    # date row: [d10][d1] / [mo10][mo1]
    slash = dt.char('/')
    slash_w = slash.width + 8
    date_w = 4 * dt.cell + slash_w
    x0 = CX - date_w // 2
    xd = [x0, x0 + dt.cell, x0 + 2 * dt.cell + slash_w, x0 + 3 * dt.cell + slash_w]
    slash_pos = (x0 + 2 * dt.cell + 4, y_date)

    # battery: icon then left-aligned percent, the pair centred for a 2-digit value
    pair_w = bat[0].width + 6 + 2 * bp.cell
    xb = CX - pair_w // 2
    xbp = xb + bat[0].width + 6
    ybp = y_bat + (bat[0].height - bp.h) // 2

    # static overlays (colon + slash), normal and AOD
    def overlay(c_img, s_img):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        im.alpha_composite(c_img, colon_pos)
        im.alpha_composite(s_img, slash_pos)
        bb = im.getbbox()
        return im.crop(bb), bb[:2]
    ov, ov_pos = overlay(colon, slash)
    ov_aod, ov_aod_pos = overlay(tm_aod.char(':'), dt_aod.char('/'))

    # ---- image table (name = 1-based index, 3 digits) ----
    images = []

    def add(im):
        images.append(im)
        return f'{len(images):03d}'

    blank_prev = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    add(previews['thumb'] if previews else blank_prev.resize(THUMB))   # 001 picker thumbnail
    n_black = add(Image.new('RGBA', (1, 1), (0, 0, 0, 255)))               # 002 background pixel
    n_prev = add(previews['full'] if previews else blank_prev)             # 003 full preview
    n_ov = add(ov)
    n_ov_aod = add(ov_aod)

    def addset(ims):
        return [add(i) for i in ims]
    tdig, tdig_aod = addset(tm.digits()), addset(tm_aod.digits())
    ddig, ddig_aod = addset(dt.digits()), addset(dt_aod.digits())
    sdig = addset(steps.digits())
    bicons = addset(bat)
    bdig = addset(bp.digits())

    # ---- layout ----
    def img_el(i, name, x, y, aod):
        return (5, [(1, i), (2, 1), (4, [(1, name), (2, [(1, x), (2, y)]), (5, aod)])])

    def list_el(i, names, x, y, src, aod):
        return (5, [(1, i), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x), (2, y)]), (3, src), (6, aod)])])

    def num_inner(i, names, x, y, align, src, aod=0):
        return [(1, i), (2, 3), (6, [*[(1, n) for n in names], (2, b''), (3, [(1, x), (2, y)]),
                                     (4, align), (5, src), (6, b''), (7, 0), (8, 0), (13, aod)])]

    bg = [(1, 0), (2, 0), (4, n_prev),
          img_el(0, n_black, 0, 0, 0),
          img_el(1, n_ov, *ov_pos, 0)]
    if not aod_slot:
        bg.append(img_el(2, n_ov_aod, *ov_aod_pos, 1))
    aod_sets = () if aod_slot else ((1, tdig_aod),)
    aod_dsets = () if aod_slot else ((1, ddig_aod),)

    time_layer = [(1, 1), (2, 0), (4, b'')]
    k = 0
    for aod, dig in ((0, tdig), *aod_sets):
        for src, n, x in ((SRC['h10'], 3, xt[0]), (SRC['h1'], 10, xt[1]),
                          (SRC['m10'], 6, xt[2]), (SRC['m1'], 10, xt[3])):
            time_layer.append(list_el(k, dig[:n], x, y_time, src, aod))
            k += 1

    date_layer = [(1, 2), (2, 0), (4, b'')]
    k = 0
    for aod, dig in ((0, ddig), *aod_dsets):
        for src, n, x in ((SRC['d10'], 4, xd[0]), (SRC['d1'], 10, xd[1]),
                          (SRC['mo10'], 2, xd[2]), (SRC['mo1'], 10, xd[3])):
            date_layer.append(list_el(k, dig[:n], x, y_date, src, aod))
            k += 1

    steps_box = [(1, 20), (2, y_steps - 10), (3, W - 40), (4, steps.h + 20)]
    widgets = [(1, 3), (2, 0),
               (8, [(1, 0), (2, 0), (5, steps_box),
                    # align 1 (centre): the watch takes y as the vertical centre too (seen on the watch)
                    (6, num_inner(0, sdig, CX, y_steps + steps.h // 2, 1, SRC['steps'])), (8, APP_STEPS)]),
               (8, [(1, 1), (2, 0), (5, [(1, xb), (2, y_bat - 6), (3, pair_w), (4, bat[0].height + 12)]),
                    (6, [(1, 0), (2, 2), (5, [*[(1, n) for n in bicons], (2, [(1, xb), (2, y_bat)]),
                                              (3, SRC['bat_level']), (6, 0)])]),
                    (6, num_inner(1, bdig, xbp, ybp, 0, SRC['bat_pct'])),
                    (8, APP_BATTERY)])]

    if aod_slot:
        widgets = add_aod_slot(widgets, add, med, y_time, tm.h, y_date)

    layout = pb.enc([(1, bg), (1, widgets), (1, date_layer), (1, time_layer),
                     (2, title), (3, 'Unnamed')])

    os.makedirs(out_dir, exist_ok=True)
    face = os.path.join(out_dir, 'com.huawei.watchface')
    hwface.write(face, layout, [hwface.encode(*hwface.from_pil(i)) for i in images])
    return face


SLOT_BOX = (24, 60, 360, 380)    # x, y, w, h: covers time to battery, so the editor highlights that area


def add_aod_slot(widgets, add, med, y_time, time_h, y_date):
    """Insert the always-on options (layer field 7) and the slot widget into the widgets layer.

    Structure copied from a working face (sample D): options come before the widgets and the slot
    widget is {1 idx, 2 1, 3 allowed ids as bytes, 4 default id, 5 box}. Inside an option the watch
    ignores an element's field 2 position; it places images by field 4 {x, y} and lists by field 5
    {x, y}, relative to the slot box (Stack Lab 3). Field 2 gets the same values for readability.
    Each option draws its clock with the always-on flag set, plus a small label on the normal face
    so the chosen option is visible. The customise list names each option by its app id.
    """
    bx, by, bw, bh = SLOT_BOX
    font = ImageFont.truetype(med, 15)
    frame = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(frame).rounded_rectangle((1, 1, bw - 2, bh - 2), radius=40, outline=(255, 255, 255, 255), width=3)
    n_frame = add(frame)
    options = []
    for oid, label, size, with_date, app in AOD_OPTIONS:
        els, thumb = [], Image.new('RGBA', (bw, bh), (0, 0, 0, 255))

        def put_img(im, x, y, aod):
            n = add(im)
            els.append((2, [(1, len(els)), (2, 1), (4, [(1, n), (2, [(1, x - bx), (2, y - by)]),
                                                        (4, [(1, x - bx), (2, y - by)]), (5, aod)])]))
            thumb.alpha_composite(im, (x - bx, y - by))

        def put_list(names, ims, x, y, code, sample):
            els.append((2, [(1, len(els)), (2, 2), (5, [*[(1, n) for n in names], (2, [(1, x - bx), (2, y - by)]),
                                                        (3, code), (5, [(1, x - bx), (2, y - by)]), (6, 1)])]))
            thumb.alpha_composite(ims[sample], (x - bx, y - by))

        if size:
            g = Glyphs(ImageFont.truetype(med, size), AOD_GREEN, gap=round(size * 0.08), outline=2)
            ims = g.digits()
            names = [add(i) for i in ims]
            colon = g.char(':')
            cw = colon.width + round(size * 0.15)
            x0 = CX - (4 * g.cell + cw) // 2
            y = y_time + (time_h - g.h) // 2
            for i, (code, n, smp) in enumerate(((59, 3, 1), (60, 10, 4), (61, 6, 3), (62, 10, 5))):
                x = x0 + i * g.cell + (cw if i >= 2 else 0)
                put_list(names[:n], ims, x, y, code, smp)
            put_img(colon, x0 + 2 * g.cell + (cw - colon.width) // 2, y, 1)
            if with_date:
                gd = Glyphs(ImageFont.truetype(med, 34), AOD_GREEN, gap=3, outline=1)
                dims = gd.digits()
                dnames = [add(i) for i in dims]
                slash = gd.char('/')
                sw = slash.width + 8
                x0 = CX - (4 * gd.cell + sw) // 2
                for i, (code, n, smp) in enumerate(((70, 4, 2), (71, 10, 8), (41, 2, 1), (42, 10, 1))):
                    x = x0 + i * gd.cell + (sw if i >= 2 else 0)
                    put_list(dnames[:n], dims, x, y_date, code, smp)
                put_img(slash, x0 + 2 * gd.cell + 4, y_date, 1)
        # label on the normal face, bottom of the slot box
        mark = Image.new('RGBA', (120, 20), (0, 0, 0, 0))
        ImageDraw.Draw(mark).text((60, 10), f'AOD {label}', font=font, fill=MARK, anchor='mm')
        put_img(mark, CX - 60, by + bh - 34, 0)
        options.append((7, [(1, oid), *els, (3, add(thumb)), (4, n_frame), (5, app)]))

    head, rest = widgets[:2], widgets[2:]
    slot = (8, [(1, len(rest)), (2, 1), (3, bytes(o[0] for o in AOD_OPTIONS)), (4, AOD_DEFAULT),
                (5, [(1, bx), (2, by), (3, bw), (4, bh)])])
    return head + options + rest + [slot]


def jpg(im):
    b = io.BytesIO()
    im.convert('RGB').save(b, 'JPEG', quality=92)
    return b.getvalue()


def two_pass(build_fn, font_dir, out_dir, title):
    """Build, draw the result with the simulator, rebuild with those renders as previews, package."""
    face = build_fn(font_dir, os.path.join(out_dir, 'pass1'))
    simulate.main(face, os.path.join(out_dir, 'sim.png'))
    simulate.main(face, os.path.join(out_dir, 'sim_aod.png'), aod=True)
    full = Image.open(os.path.join(out_dir, 'sim.png')).convert('RGBA')
    aod = Image.open(os.path.join(out_dir, 'sim_aod.png')).convert('RGBA')
    face = build_fn(font_dir, os.path.join(out_dir, 'pass2'),
                    previews={'full': full, 'thumb': full.resize(THUMB, Image.LANCZOS)})
    return package(face, out_dir, title, full, aod)


def main(font_dir, out_dir, aod_slot=False):
    if aod_slot:
        title = TITLE + ' AOD'
        two_pass(lambda f, o, previews=None: build(f, o, previews, aod_slot=True, title=title),
                 font_dir, out_dir, title)
    else:
        two_pass(build, font_dir, out_dir, TITLE)


def package(face, out_dir, title, full, aod):
    desc = f'''<?xml version="1.0" encoding="UTF-8"?>
<HwTheme>
  <title>{title}</title>
  <title-cn>{title}</title-cn>
  <author>Stack</author>
  <designer>Stack</designer>
  <screen>HWHD14</screen>
  <version>2.7.1</version>
  <font>Default</font>
  <font-cn>默认</font-cn>
  <briefinfo>{{"en_US":"{title}"}}</briefinfo>
</HwTheme>
'''
    out = os.path.join(out_dir, title.replace(' ', '_') + '_Band11.hwt')
    # entry attributes copied from a working face: system 0, files 0644, folder 0755 + DOS dir flag
    def put(z, name, data, is_dir=False):
        zi = zipfile.ZipInfo(name, date_time=(2026, 11, 28, 12, 0, 0))
        zi.create_system = 0
        if is_dir:
            zi.external_attr = 0x41ED0010
            zi.compress_type = zipfile.ZIP_STORED
        else:
            zi.external_attr = 0x01A40000
            zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, data)

    with zipfile.ZipFile(out, 'w') as z:
        put(z, 'com.huawei.watchface', open(face, 'rb').read())
        put(z, 'description.xml', desc.encode())
        put(z, 'preview/', b'', is_dir=True)
        put(z, 'preview/aod.jpg', jpg(aod.resize((570, 960), Image.LANCZOS)))
        put(z, 'preview/cover.jpg', jpg(full.resize((570, 960), Image.LANCZOS)))
        put(z, 'preview/icon_small.jpg', jpg(full.resize((231, 390), Image.LANCZOS)))
    print('wrote', out, os.path.getsize(out), 'bytes')
    return out


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], aod_slot='--aod-slot' in sys.argv[3:])
