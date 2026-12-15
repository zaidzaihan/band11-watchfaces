"""Check a .hwt before sending it to the band.

1. Schema: decode the layout with Huawei's own definition (template_watch2.proto, from Theme Studio) using
   protoc, then walk every message for missing required fields (protoc lets those through; a missing one
   is what hung the band in the first animation test).
2. Images: every image a layer names exists in the image table and fits on the 286 x 482 screen.
4. Image memory, counted the way Theme Studio does (limitPsram): every image layer, lists count their first
   image only, animations every frame, repeats free. 7.9 MB works on the band; the real limit is unknown.
3. Value codes: compare each list / animation value code with the codes Theme Studio allows for that
   layer type (check/allowed_value_types.json). Codes outside it are flagged as unofficial: they may still
   work (the band accepts some), but nothing guarantees it.

Usage: python3 -I check_face.py FACE.hwt [more.hwt ...]
AOD: lit pixels of every ambient layer (lists: their brightest image) against Huawei's 20 % limit.
Exit code 1 if any hard error (schema or images) is found.
"""
import io
import json
import os
import struct
import subprocess
import tempfile
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hwface  # noqa: E402
import pb  # noqa: E402

W, H = 286, 482
PROTO_DIR = os.path.join(HERE, 'check')
PROTO = 'template_watch2_clean.proto'
KNOWN_OK_MB = 7.9          # Meadow Hours 2, counted Huawei's way, works on the Band 11
ALLOWED = json.load(open(os.path.join(PROTO_DIR, 'allowed_value_types.json')))


def load_schema():
    """{message: {field number: (label, type, name)}} from Huawei's .proto (messages are flat inside TemplateWatch2)."""
    import re
    msgs, enums, cur, depth, stack = {}, set(), None, 0, []
    for line in open(os.path.join(PROTO_DIR, PROTO)):
        line = line.split('//')[0].strip()
        m = re.match(r'(message|enum|oneof)\s+(\w+)\s*\{', line)
        if m:
            stack.append((m.group(1), m.group(2)))
            if m.group(1) == 'message':
                msgs.setdefault(m.group(2), {})
            elif m.group(1) == 'enum':
                enums.add(m.group(2))
            continue
        if line.startswith('}'):
            stack.pop()
            continue
        if not stack or stack[-1][0] == 'enum':
            continue
        msg = next(n for k, n in reversed(stack) if k == 'message')
        f = re.match(r'(?:(required|optional|repeated)\s+)?([\w.]+)\s+(\w+)\s*=\s*(\d+)', line)
        if f:
            label = f.group(1) or 'oneof'
            msgs[msg][int(f.group(4))] = (label, f.group(2).split('.')[-1], f.group(3))
    return msgs, enums


SCHEMA, ENUMS = load_schema()


def walk(raw, msg, path, errors, warnings):
    """Check required fields are present in every message, recursively, on the raw bytes."""
    fields = SCHEMA[msg]
    seen = {}
    for f, wt, v in pb._parse(raw):
        seen.setdefault(f, []).append((wt, v))
    for num, (label, typ, name) in fields.items():
        if label == 'required' and num not in seen:
            errors.append(f'{path}: {msg}.{name} (field {num}) is required but missing')
    for num, vals in seen.items():
        if num not in fields:
            warnings.append(f'{path}: field {num} is not in {msg}')
            continue
        label, typ, name = fields[num]
        if typ in SCHEMA:
            for i, (wt, v) in enumerate(vals):
                walk(v, typ, f'{path}.{name}' + (f'[{i}]' if len(vals) > 1 else ''), errors, warnings)


def face_bin(path):
    z = zipfile.ZipFile(path)
    inner = z.read('com.huawei.watchface')
    if inner[:2] == b'PK':
        inner = zipfile.ZipFile(io.BytesIO(inner)).read('watchface.bin')
    return inner


def check(path):
    errors, warnings = [], []
    b = face_bin(path)
    with tempfile.NamedTemporaryFile(suffix='.bin') as tmp:
        tmp.write(b)
        tmp.flush()
        ver, layout, recs = hwface.read(tmp.name)

    # 1. schema
    r = subprocess.run(['protoc', f'-I{PROTO_DIR}', '--decode=TemplateWatch2', PROTO],
                       input=layout, capture_output=True)
    if r.returncode != 0:
        errors.append('schema: ' + r.stderr.decode().strip().replace('\n', ' | '))
    walk(layout, 'TemplateWatch2', 'face', errors, warnings)     # protoc does not enforce required fields

    # 2. images
    sizes = {}
    for i, rec in enumerate(recs):
        w, h = struct.unpack('<HH', rec[4:8]) if rec else (0, 0)
        sizes[f'{i + 1:03d}'] = (w, h)
    tree = pb.dec(layout)

    def need(name, x=None, y=None, where=''):
        if name not in sizes:
            errors.append(f'image {name} missing ({where})')
            return
        if x is not None:
            w, h = sizes[name]
            if x < 0 or y < 0 or x + w > W or y + h > H:
                warnings.append(f'image {name} {w}x{h} at ({x},{y}) goes off screen ({where})')

    def xy(p):
        return pb.get(p, 1, 0), pb.get(p, 2, 0)

    def value(code, kind, where):
        ok = ALLOWED.get(kind)
        if ok is not None and code not in ok:
            warnings.append(f'unofficial value code {code} for {kind} ({where})')

    for e_no, el in enumerate(pb.getall(tree, 1)):
        label = pb.get(el, 1)
        for layer in pb.getall(el, 5):
            where = f'element {label}, layer {pb.get(layer, 1)}'
            kind = pb.get(layer, 2)
            if kind == 1:
                d = pb.get(layer, 4)
                need(pb.get(d, 1), *xy(pb.get(d, 2)), where=where)
            elif kind == 2:
                d = pb.get(layer, 5)
                x, y = xy(pb.get(d, 2))
                for n in pb.getall(d, 1):
                    need(n, x, y, where)
                value(pb.get(d, 3), 'selectedRes', where)
        for an in pb.getall(el, 9):
            where = f'element {label}, animation {pb.get(an, 1)}'
            kind = pb.get(an, 2)
            if kind == 11:
                d = pb.get(an, 3)
                x, y = xy(pb.get(d, 2))
                frames = pb.getall(d, 1)
                if len(frames) > 48:
                    errors.append(f'{len(frames)} frames, max 48 ({where})')
                for n in frames:
                    need(n, x, y, where)
            elif kind == 12:
                d = pb.get(an, 4)
                x, y = xy(pb.get(d, 11))
                for f in range(1, 11):
                    frames = pb.getall(d, f)
                    if len(frames) > 5:
                        errors.append(f'set {f - 1}: {len(frames)} frames, max 5 ({where})')
                    for n in frames:
                        need(n, x, y, where)
                value(pb.get(d, 13), 'selectedOrderedRes', where)
                counts = [len(pb.getall(d, f)) for f in range(1, 11)]
                if len(set(counts)) > 1:
                    errors.append(f'frame sets have different frame counts {counts}: the band plays every set with '
                                  f'set 0\'s count, so it will look frozen ({where})')
    # Huawei's own count (Theme Studio limitPsram): every image layer, a list counts only its first image,
    # animations count every frame, an image already counted is free; 4 bytes per pixel. Skips the
    # previews (res_preview) and ambient-only layers.
    used, hw = set(), 0

    def cost(names):
        nonlocal hw
        for n in names:
            if n not in used:
                used.add(n)
                w, h = sizes.get(n, (0, 0))
                hw += 4 * w * h
    for el in pb.getall(tree, 1):
        for layer in pb.getall(el, 5):
            kind = pb.get(layer, 2)
            if kind == 1:
                d = pb.get(layer, 4)
                if pb.get(d, 5, 0) != 1:
                    cost([pb.get(d, 1)])
            elif kind == 2:
                d = pb.get(layer, 5)
                if pb.get(d, 6, 0) != 1:
                    cost(pb.getall(d, 1)[:1])
        for an in pb.getall(el, 9):
            d = pb.get(an, 3) if pb.get(an, 2) == 11 else pb.get(an, 4)
            cost([v for k, v in d if isinstance(v, str)])
    mb = hw / 1e6

    # 5. AOD: Theme Studio's rule is at most 20 % non-black pixels on the always-on display
    lit_cache = {}

    def lit(name):
        if name not in lit_cache:
            idx = int(name) - 1
            w, h, px = hwface.decode(recs[idx]) if 0 <= idx < len(recs) else (0, 0, [])
            lit_cache[name] = sum(1 for v in px if (v >> 24) and (v & 0xFFFFFF))
        return lit_cache[name]
    aod_lit = 0
    for el in pb.getall(tree, 1):
        for layer in pb.getall(el, 5):
            kind = pb.get(layer, 2)
            if kind == 1:
                d = pb.get(layer, 4)
                if pb.get(d, 5, 0) in (1, 2):
                    aod_lit += lit(pb.get(d, 1))
            elif kind == 2:
                d = pb.get(layer, 5)
                if pb.get(d, 6, 0) in (1, 2):
                    aod_lit += max(lit(n) for n in pb.getall(d, 1))
    aod_pct = 100 * aod_lit / (W * H)
    # Huawei's store guideline (battery, burn-in); the band itself accepts more (Depth Astronaut: 24.8 %)
    warnings.append(f'AOD lights up to {aod_pct:.1f} % of the screen'
                    + (' - above Huawei\'s 20 % guideline (more battery use and burn-in)' if aod_pct > 20 else ' (guideline 20 %)'))
    if mb > KNOWN_OK_MB:
        warnings.append(f'image memory {mb:.1f} MB is above the largest face known to work on the band '
                        f'({KNOWN_OK_MB} MB); the real limit is unknown')
    return errors, warnings, mb


if __name__ == '__main__':
    bad = False
    for p in sys.argv[1:]:
        errors, warnings, mb = check(p)
        print(('FAIL ' if errors else 'OK   ') + f'{os.path.basename(p)}  (image memory {mb:.1f} MB, Huawei count)')
        for e in errors:
            print('   error:  ', e)
        for w in sorted(set(warnings)):
            print('   warning:', w)
        bad |= bool(errors)
    sys.exit(1 if bad else 0)
