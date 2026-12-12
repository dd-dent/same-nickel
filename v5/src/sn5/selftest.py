"""Fast checks that must stay green: determinism, the ledger, the parser, every tape."""

import json
from pathlib import Path

from .match import Match, Refused, state_hash
from .world import World


def run(tapes_dir, tapes=True):
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        print(f"{'✓' if cond else '✗'} {name}{(': ' + detail) if detail and not cond else ''}")

    a, b = Match(11, seats={"P": "rules"}, rouses=4), Match(11, seats={"P": "rules"}, rouses=4)
    check("same seed, same world", state_hash(a.world) == state_hash(b.world))
    w = a.world
    check("nickel conserved to the gram", w.nickel_total() == w.ni0,
          f"{w.nickel_total()} vs {w.ni0}")
    check("all matter conserved to the gram", w.mass_total() == w.mass0,
          f"{w.mass_total()} vs {w.mass0}")
    m = Match(3, rouses=2)
    for junk in ("D9 → haul M-01", "D1 → haul M-99", "D1 → fly to the moon",
                 "build → battleship", "D1 → haul M-01 chunk[9000]", "hello"):
        try:
            m.submit("P", junk)
            check(f"refuses {junk!r}", False)
        except Refused:
            check(f"refuses {junk!r}", True)
    m.submit("P", "D1 → haul M-01 chunk[300] cruise[40]\nbuild → drone\nnote → &status:test|")
    check("a good reply advances", m.rouse == 1)
    for f in sorted(Path(tapes_dir).glob("*.json")) if tapes else ():
        tape = json.loads(f.read_text())
        rm, problems = Match.replay(tape)
        check(f"tape {f.name}", not problems, "; ".join(problems))
    _ = World
    print("selftest", "green" if ok else "RED")
    return 0 if ok else 1
