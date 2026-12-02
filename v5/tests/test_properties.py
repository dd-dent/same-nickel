"""Property tests: whatever a seat writes, the world keeps its books and its tape.

Profiles live in conftest.py (ci by default; HYPOTHESIS_PROFILE=deep for a
long soak). A failure prints a reproduce blob; paste it into
@reproduce_failure to rerun the exact case.
"""

import json

import pytest
from hypothesis import given, note
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import cfg
from sn5.dialect import parse
from sn5.match import Match, Refused, state_hash
from sn5.world import World
from strategies import GARBAGE, reply

SEEDS = st.integers(min_value=0, max_value=2**32 - 1)
MODES = st.sampled_from(["race", "sandbox"])
EMPTY = "{state:intensity|waiting[0.5]|}"


def books_balance(w):
    assert w.mass_total() == w.mass0, f"mass drifted at t={w.t}"
    assert w.nickel_total() == w.ni0, f"nickel drifted at t={w.t}"
    if w.since("5.4"):  # and every gram of deuterium: what came, what was made = where it is + what burned
        ships = list(w.ships.values()) + w.lost
        assert (w.k("START")["d"] + w.ledger["d_sieved"]
                == w.stock["d"] + sum(s.fuel for s in ships) + sum(s.d_burned for s in ships)), \
            f"deuterium drifted at t={w.t}"
    for f in w.furnaces:  # 5.3: and every joule of a furnace's heat
        if f.heat is not None:
            b = f.heat
            books = (b["mirror"] - b["radiated"] - b["skimmed"] - b["rim"] - b["reset"]
                     - b["drawn"] + b["clamp"])
            assert abs(books - f.h) <= 1e-9 * max(1.0, b["mirror"] + b["radiated"]), \
                f"{f.id} heat books off by {books - f.h:g} J at t={w.t}"


def play(seed, mode, rouses, data, garbage_odds=0.25):
    """Drive a mind seat with drawn replies. Checks the books every simulated hour."""
    m = Match(seed, mode, {"P": "mind"}, rouses)
    steps = {"n": 0}

    def hourly(w):
        steps["n"] += 1
        if steps["n"] % cfg.STEPS_PER_H == 0:
            books_balance(w)

    m.world.observer = hourly
    while not m.done:
        hostile = data.draw(st.floats(0, 1)) < garbage_odds
        text = data.draw(GARBAGE) if hostile else reply(m.world, data)
        note(f"rouse {m.rouse}: {text!r}")
        try:
            m.submit("P", text)
        except Refused as e:
            assert e.refusals, "a refusal must say what to fix"
            m.submit("P", EMPTY)
        books_balance(m.world)
    m.world.observer = None
    return m


@given(seed=SEEDS, mode=MODES, rouses=st.integers(1, MAX_ROUSES), data=st.data())
def test_any_orders_conserve_every_gram_and_replay_bit_for_bit(seed, mode, rouses, data):
    m = play(seed, mode, rouses, data)
    tape = json.loads(json.dumps(m.to_tape()))  # through JSON, as it lives on disk
    again, problems = Match.replay(tape)
    assert problems == []
    assert again.summaries == m.summaries  # the per-rouse hash chain, link by link
    assert state_hash(again.world) == state_hash(m.world)


@given(seed=SEEDS, data=st.data())
def test_a_tampered_link_is_caught_at_its_rouse(seed, data):
    m = play(seed, "sandbox", 3, data, garbage_odds=0.0)
    tape = json.loads(json.dumps(m.to_tape()))
    i = data.draw(st.integers(0, len(tape["summaries"]) - 1))
    h = tape["summaries"][i]["hash"]
    tape["summaries"][i]["hash"] = ("0" if h[0] != "0" else "1") + h[1:]
    _, problems = Match.replay(tape)
    assert problems and problems[0].startswith(f"rouse {i + 1}:")


@given(seed=st.integers(0, 50), text=GARBAGE)
def test_the_parser_refuses_garbage_instead_of_raising(seed, text):
    orders, refusals = parse(World(seed), text)
    json.dumps(orders)  # whatever parses must be tape-able
    for r in refusals:
        assert r.startswith("&refused|") and "fix:" in r


@pytest.mark.parametrize("value", ["inf", "1e308", "nan", "1e-9", "0.0001"])
def test_extreme_cruise_and_chunk_values_do_not_break_the_world(value):
    m = Match(11, "sandbox", {"P": "mind"}, 2)
    lines = [f"{sid} → haul {rock} chunk[{value}] cruise[{value}]"
             for sid, rock in zip(sorted(m.world.ships), sorted(m.world.rocks))]
    for _ in range(2):
        try:
            m.submit("P", "\n".join(lines))
        except Refused:
            m.submit("P", EMPTY)
        books_balance(m.world)
    tape = json.loads(json.dumps(m.to_tape()))
    assert Match.replay(tape)[1] == []


@given(seed=SEEDS, data=st.data())
def test_tanks_running_dry_anywhere_coast_instead_of_crashing(seed, data):
    """The PR #1 review crash, generalised: at a drawn moment, every drone in
    flight is left with next to no ice, wherever it is and whatever blocks it.
    A seat cannot drain a tank, so the test does, and re-bases mass0 when it does."""
    m = Match(seed, "sandbox", {"P": "mind"}, 3)
    w = m.world
    rocks = sorted(w.rocks)
    at_step = data.draw(st.integers(60, 2 * cfg.STEPS_PER_H * 24), label="drain at step")
    left = data.draw(st.integers(0, cfg.RESERVE_PROP), label="prop_g left")
    n = {"steps": 0}

    def drain(w):
        n["steps"] += 1
        if n["steps"] == at_step:
            for s in w.ships.values():
                if s.at is None:
                    s.prop = min(s.prop, left)
            w.mass0 = w.mass_total()

    w.observer = drain
    while not m.done:
        lines = [f"{sid} → haul {data.draw(st.sampled_from(rocks), label=sid)}"
                 for sid in sorted(w.ships)]
        m.submit("P", "\n".join(lines))
        books_balance(w)
