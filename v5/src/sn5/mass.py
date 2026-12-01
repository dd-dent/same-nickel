"""Mass is integer grams. Same nickel, literally.

Every split of a mixed pool (a cut from a rock, a rim cut into alloy, a
refinery batch) goes through `take`, which floors each share and hands the
leftover grams, one at a time, to whichever component has the most still
in the pool. That rule is the whole remainder policy: nothing is created,
nothing is lost, and the order is fixed so replays agree.
"""

G_PER_T = 1_000_000
G_PER_KG = 1_000


def t(tonnes):
    """Tonnes to grams, exactly, for whole or simply-fractional figures in cfg."""
    return int(round(tonnes * G_PER_T))


def total(pool, keys=("slag", "fe", "ni")):
    return sum(pool[k] for k in keys)


def take(pool, grams, keys=("slag", "fe", "ni")):
    """Remove `grams` from `pool` in proportion to its makeup; return the share."""
    whole = sum(pool[k] for k in keys)
    if grams >= whole:
        out = {k: pool[k] for k in keys}
    else:
        out = {k: grams * pool[k] // whole for k in keys}
        rem = grams - sum(out.values())
        while rem > 0:
            k = max(keys, key=lambda k: (pool[k] - out[k], k))
            out[k] += 1
            rem -= 1
    for k in keys:
        pool[k] -= out[k]
    return out


def tonnes(grams):
    return grams / G_PER_T
