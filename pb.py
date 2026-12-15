"""Minimal protobuf tree encode/decode for the watchface layout (no schema)."""


def _varint(n):
    out = bytearray()
    while True:
        c = n & 0x7F
        n >>= 7
        if n:
            out.append(c | 0x80)
        else:
            out.append(c)
            return bytes(out)


def enc(fields):
    """fields: list of (field_no, value); value is int, str, bytes or a nested list."""
    out = bytearray()
    for f, v in fields:
        if isinstance(v, int):
            out += _varint(f << 3 | 0) + _varint(v)
        else:
            if isinstance(v, list):
                v = enc(v)
            elif isinstance(v, str):
                v = v.encode()
            out += _varint(f << 3 | 2) + _varint(len(v)) + v
    return bytes(out)


def _rd(b, i):
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7F) << s
        s += 7
        if c < 0x80:
            return r, i


def _parse(b):
    out, i = [], 0
    try:
        while i < len(b):
            k, i = _rd(b, i)
            f, wt = k >> 3, k & 7
            if f == 0:
                return None
            if wt == 0:
                v, i = _rd(b, i)
            elif wt == 2:
                n, i = _rd(b, i)
                if i + n > len(b):
                    return None
                v = b[i:i + n]
                i += n
            else:
                return None
            out.append((f, wt, v))
    except IndexError:
        return None
    return out


def dec(b):
    """Decode to a tree; short printable payloads become str, parsable ones become lists."""
    res = []
    for f, wt, v in _parse(b):
        if wt == 2:
            printable = len(v) > 0 and all(32 <= c < 127 for c in v)
            sub = _parse(v) if v else None
            if printable and (sub is None or len(v) <= 4 or v.isalnum() or b'.' in v):
                v = v.decode()
            elif sub is not None and v:
                v = dec(v)
        res.append((f, v))
    return res


def get(tree, f, default=None):
    for k, v in tree:
        if k == f:
            return v
    return default


def getall(tree, f):
    return [v for k, v in tree if k == f]
