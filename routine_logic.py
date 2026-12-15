"""Turn a schedule (anything that depends on the hour and minute) into stacked single-value layers.

The band can only key a layer on ONE data code. On a plain black face, layers stacked on top of each other
act as a priority list: the topmost layer that draws something wins. `solve` builds such a stack greedily
(a decision list). It is checked against BOTH possible meanings of code 99, which Huawei names
DATA_LUNAR_TWELVE_HOURS: twelve 2-hour periods (0 = 23:00-00:59) or the plain 24 h hour, so a face built
from it is right for the chosen meaning (`worlds`). No single stack fits both meanings (checked). The band runs in 12 h mode (59/60 give 12 h digits; checked on the band).
"""


def codes(world, h, m):
    h12 = (h - 1) % 12 + 1
    return {99: ((h + 1) % 24) // 2 if world == 'periods' else h,
            59: h12 // 10, 60: h12 % 10, 50: int(h >= 12), 61: m // 10}


VALUES = {99: range(24), 59: range(2), 60: range(10), 50: range(2), 61: range(6)}


def solve(target, minute_steps=(0, 10, 20, 30, 40, 50), worlds=('periods',)):
    """target(h, m) -> label. Returns layers top-first as [(code, {value: label})], or raises."""
    states = [(w, h, m) for w in worlds for h in range(24) for m in minute_steps]
    rules = []
    while states:
        best = None
        for code in VALUES:
            groups = {}
            for w, h, m in states:
                groups.setdefault(codes(w, h, m)[code], set()).add(target(h, m))
            good = {v: next(iter(ls)) for v, ls in groups.items() if len(ls) == 1}
            covered = sum(1 for w, h, m in states if codes(w, h, m)[code] in good)
            if good and (best is None or covered > best[2]):
                best = (code, good, covered)
        if best is None:
            raise ValueError('not buildable: stuck at ' + str(sorted({(h, m) for _, h, m in states})[:12]))
        rules.append(best[:2])
        states = [(w, h, m) for w, h, m in states if codes(w, h, m)[best[0]] not in best[1]]
    return rules


def check(rules, target, minute_steps=(0, 10, 20, 30, 40, 50), worlds=('periods',)):
    """Simulate the stack for every time in both meanings of code 99."""
    for w in worlds:
        for h in range(24):
            for m in minute_steps:
                c = codes(w, h, m)
                got = next((good[c[code]] for code, good in rules if c[code] in good), None)
                assert got == target(h, m), (w, h, m, got, target(h, m))
