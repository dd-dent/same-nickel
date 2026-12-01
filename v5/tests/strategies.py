"""Hypothesis strategies for seats: well-formed orders, edge values, and garbage.

Orders are drawn against the live world (which drones and rocks exist now),
rendered to text, and submitted through the real parser, so the dialect is
under test along with the engine.
"""

from hypothesis import strategies as st

from sn5 import cfg

# numbers a hostile mind might write; mostly the ones a sane one would
ODD = st.sampled_from(["0", "10", "2000", "1e-9", "1e308", "-0", "inf", "nan", "-inf",
                       "0.0001", "9999999", "", "x", "1_000", "-10", "3000"])


def _num(lo, hi):
    sane = st.floats(min_value=lo, max_value=hi, allow_nan=False).map(lambda x: f"{x:g}")
    return st.one_of(sane, sane, sane, ODD)


CHUNK = _num(10.0, 2000.0)
CRUISE = _num(0.0, 3000.0)


def task_line(world, data):
    ids = sorted(world.ships, key=lambda k: int(k[1:]))
    rocks = sorted(world.rocks)
    if not ids:
        return None
    who = data.draw(st.lists(st.sampled_from(ids), min_size=1, max_size=3, unique=True))
    kind = data.draw(st.sampled_from(["haul", "haul", "haul", "home", "hold"]))
    if kind != "haul":
        return f"{','.join(who)} → {kind}"
    opts = ""
    if data.draw(st.booleans()):
        opts += f" chunk[{data.draw(CHUNK)}]"
    if data.draw(st.booleans()):
        opts += f" cruise[{data.draw(CRUISE)}]"
    return f"{','.join(who)} → haul {data.draw(st.sampled_from(rocks))}{opts}"


def reply(world, data):
    """A plausible reply: may or may not parse; must never crash anything."""
    lines = ["{state:intensity|testing[0.9]|}"]
    for _ in range(data.draw(st.integers(0, 4))):
        line = task_line(world, data)
        if line:
            lines.append(line)
    if data.draw(st.booleans()):
        builds = data.draw(st.lists(st.sampled_from(list(cfg.BUILDS)), max_size=3))
        if builds:
            lines.append("build → " + ", ".join(builds))
    if data.draw(st.booleans()):
        lines.append(f"furnace → start[{data.draw(st.sampled_from(['now', 'dawn']))}]")
    if data.draw(st.booleans()):
        lines.append("note → " + data.draw(st.text(max_size=40)).replace("\n", " "))
    return "\n".join(lines)


GARBAGE = st.one_of(
    st.text(max_size=300),
    st.text(alphabet="D1M-0→>,[]{}|:\n haulchunkcruisebuildfurnace", max_size=200),
    st.binary(max_size=200).map(lambda b: b.decode("utf-8", "replace")),
)
