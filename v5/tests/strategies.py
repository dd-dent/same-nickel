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
    kind = data.draw(st.sampled_from(["haul", "haul", "haul", "home", "hold"] + ["guard"] * 2 * world.since("5.28")))
    if kind == "guard":
        near = [q.want or q.at for q in world.rigs.values()] + rocks
        nerve = f" nerve[{data.draw(_num(0.0, 1.0))}]" if data.draw(st.booleans()) else ""
        return f"{','.join(who)} → guard {data.draw(st.sampled_from(near))}{nerve}"
    if kind != "haul":
        return f"{','.join(who)} → {kind}"
    opts = ""
    if data.draw(st.booleans()):
        opts += f" chunk[{data.draw(CHUNK)}]"
    if data.draw(st.booleans()):
        opts += f" cruise[{data.draw(CRUISE)}]"
    if world.since("5.24") and data.draw(st.booleans()):
        opts += f" nerve[{data.draw(_num(0.0, 1.0))}]"
    then = ""
    if world.since("5.3") and data.draw(st.booleans()):
        # backups, sometimes repeating a rock or running past THEN_MAX: the door must say so
        for r in data.draw(st.lists(st.sampled_from(rocks), min_size=1, max_size=cfg.THEN_MAX + 1)):
            then += f" then {r}"
    return f"{','.join(who)} → haul {data.draw(st.sampled_from(rocks))}{then}{opts}"


def build_item(world, data):
    kind = data.draw(st.sampled_from(list(world.k("BUILDS"))))
    if not world.since("5.3"):
        return kind
    if kind in ("scoop", "coupled"):
        fids = [f.id for f in world.furnaces] + ["F9"]
        if world.since("5.30"):  # one that is still in the line, or isn't
            fids.append(f"F{len(world.furnaces) + 1}")
        return f"{kind} {data.draw(st.sampled_from(fids))}"
    if kind == "rig" and data.draw(st.integers(0, 3)):
        return f"rig {data.draw(st.sampled_from(sorted(world.rocks)))}"
    if kind == "drone" and data.draw(st.booleans()) and world.ships:
        line = task_line(world, data)
        return "drone " + line.split("→", 1)[1].strip()
    return kind


def reply(world, data):
    """A plausible reply: may or may not parse; must never crash anything."""
    lines = ["{state:intensity|testing[0.9]|}"]
    if world.since("5.27") and data.draw(st.booleans()):
        lines.append(f"{data.draw(st.sampled_from([*world.rigs, 'S9']))} → plant {data.draw(st.sampled_from(sorted(world.rocks)))}")
    for _ in range(data.draw(st.integers(0, 4))):
        line = task_line(world, data)
        if line:
            lines.append(line)
    if data.draw(st.booleans()):
        builds = [build_item(world, data) for _ in range(data.draw(st.integers(0, 3)))]
        if builds:
            lines.append("build → " + ", ".join(builds))
    if data.draw(st.booleans()):
        policies = ["now", "dawn", "fit"] if world.since("5.5") else ["now", "dawn"]
        who = "furnace"
        if world.since("5.5") and data.draw(st.booleans()):
            who = data.draw(st.sampled_from([f.id for f in world.furnaces] + ["F9"]))
        lines.append(f"{who} → start[{data.draw(st.sampled_from(policies))}]")
    if world.since("5.5") and data.draw(st.booleans()):
        nums = data.draw(st.lists(st.integers(0, len(world.builds) + 2), min_size=1, max_size=3))
        lines.append("cancel → " + ", ".join(f"#{n}" for n in nums))
    if data.draw(st.booleans()):
        lines.append("note → " + data.draw(st.text(max_size=40)).replace("\n", " "))
    return "\n".join(lines)


GARBAGE = st.one_of(
    st.text(max_size=300),
    st.text(alphabet="D1M-0→>,[]{}|:\n haulchunkcruisebuildfurnace", max_size=200),
    st.binary(max_size=200).map(lambda b: b.decode("utf-8", "replace")),
)
