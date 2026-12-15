"""Read and write the Huawei com.huawei.watchface binary (format 2, as found in third-party Fit 3 faces).

Layout of the file:
  header 16 bytes: u16 version(=2), u16 layout_len, u32 table_len, u32 images_len, u32 zero
  layout: protobuf, layout_len bytes
  table:  table_len/8 entries of (u32 offset, u32 length), offsets relative to the images block
  images: each record = magic 0x88882345, u16 w, u16 h, then a stream of 4-byte BGRA words;
          the word 0x23456789 means "next word is a pixel, the one after is a repeat count".
"""
import struct

IMG_MAGIC = 0x88882345
RUN = 0x23456789


def read(path):
    b = open(path, 'rb').read()
    ver, lay, tab, imgl, z = struct.unpack('<HHIII', b[:16])
    assert 16 + lay + tab + imgl == len(b), "size mismatch"
    layout = b[16:16 + lay]
    t0 = 16 + lay
    d0 = t0 + tab
    images = []
    for i in range(tab // 8):
        o, l = struct.unpack('<II', b[t0 + i * 8:t0 + i * 8 + 8])
        images.append(b[d0 + o:d0 + o + l])
    return ver, layout, images


def decode(rec):
    if not rec:            # some faces keep an empty slot in the table
        return 0, 0, []
    magic, w, h = struct.unpack('<IHH', rec[:8])
    assert magic == IMG_MAGIC
    words = struct.unpack(f'<{(len(rec) - 8) // 4}I', rec[8:])
    px = []
    i = 0
    while i < len(words):
        if words[i] == RUN:
            px.extend([words[i + 1]] * words[i + 2])
            i += 3
        else:
            px.append(words[i])
            i += 1
    return w, h, px  # px: list of u32 little-endian words, bytes B,G,R,A


def encode(w, h, px, min_run=4):
    out = [struct.pack('<IHH', IMG_MAGIC, w, h)]
    words = []
    i = 0
    n = len(px)
    while i < n:
        j = i
        while j < n and px[j] == px[i]:
            j += 1
        run = j - i
        if run >= min_run or px[i] == RUN:
            words += [RUN, px[i], run]
        else:
            words += [px[i]] * run
        i = j
    out.append(struct.pack(f'<{len(words)}I', *words))
    return b''.join(out)


def write(path, layout, images, ver=2):
    table = []
    off = 0
    for rec in images:
        table.append(struct.pack('<II', off, len(rec)))
        off += len(rec)
    tab = b''.join(table)
    blob = b''.join(images)
    hdr = struct.pack('<HHIII', ver, len(layout), len(tab), len(blob), 0)
    open(path, 'wb').write(hdr + layout + tab + blob)


def to_pil(w, h, px):
    from PIL import Image
    raw = struct.pack(f'<{len(px)}I', *px)
    return Image.frombytes('RGBA', (w, h), raw, 'raw', 'BGRA')


def from_pil(im):
    im = im.convert('RGBA')
    raw = im.tobytes('raw', 'BGRA')
    px = list(struct.unpack(f'<{len(raw) // 4}I', raw))
    return im.width, im.height, px
