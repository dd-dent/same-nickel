"""Play by arbor: the tree is a transport, the tape stays the truth.

A fake tree (an ordered event log) stands in for the colony. Seats reply on
their branches, kibitzers and stale replies mix in, and a referee posts what
it owes, sometimes late, sometimes twice. Whatever the interleaving, the
tape folded from the tree must equal the tape the match server would have
made from the same accepted replies, and must replay to the same hash.
"""

import json

from hypothesis import given, settings
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import RULES, arbor
from sn5.match import Match, state_hash
from sn5.seats import rules_reply
from strategies import GARBAGE, reply

REF = {"sign": "REF/SAME-NICKEL@0000", "office": "same-nickel"}
P = {"kind": "mind", "office": "probe-office", "sign": "PROBE/X@1111"}
H = {"kind": "mind", "office": "hive-office", "sign": "HIVE/X@2222"}


class Tree:
    """An arbor tree's event log, with stream-shaped ids."""

    def __init__(self, plant):
        self.n = 1796000000000
        self.events = []
        ev = {k: v for k, v in plant.items() if k != "do"} | {"kind": "plant"}
        self.add(ev)

    def add(self, ev, at=None):
        self.n = max(self.n + 1, at or 0)
        eid = f"{self.n}-0"
        self.events.append([eid, {"e": json.dumps(ev)}])
        return eid

    def reply(self, sign, office, branch, content):
        return self.add({"kind": "reply", "from": sign, "office": office, "branch": branch,
                         "content": content})

    def referee(self, now=None, start=True):
        acts = arbor.owed(self.events, REF, "T", now, start=start)
        for a in acts:
            if a["do"] == "grow":
                self.add({"kind": "grow", "from": a["from"], "branch": a["branch"], "office": a["office"]})
            elif now is not None:
                self.add({"kind": "reply", "from": a["from"], "office": a["office"], "branch": a["branch"],
                          "content": a["content"]}, at=now)
            else:
                self.reply(a["from"], a["office"], a["branch"], a["content"])
        return acts

    def branch(self, b):
        out = []
        for _, ev in arbor.normalize(self.events):
            if ev["kind"] == "plant":
                out += [x["content"] for x in ev["branches"] if x["id"] == b]
            elif ev.get("branch") == b and "content" in ev:
                out.append(ev["content"])
        return out


def _seal(seed, seats, mode="race", rouses=3, rules="5.3"):
    return arbor.make_seal(seed, mode, rouses, seats, rules, salt="00" * 16)


def test_plant_shape_and_fog():
    seal = _seal(7, {"P": P, "H": H})
    p = arbor.plant(seal, REF)
    br = {b["id"]: b for b in p["branches"]}
    assert set(br) == {"TABLE", "SEAL", "P", "H"}
    assert br["P"]["audience"] == ["probe-office"] and br["H"]["audience"] == ["hive-office"]
    assert br["SEAL"]["audience"] == ["same-nickel"]
    assert arbor.seal_hash(seal) in br["TABLE"]["content"]
    assert '"seed"' not in br["TABLE"]["content"]
    assert "[rouse:0]" in br["P"]["content"]


def test_a_whole_match_over_the_tree():
    seal = _seal(7, {"P": P}, rouses=3)
    t = Tree(arbor.plant(seal, REF))
    for r in range(3):
        tb = arbor.fold(t.events, REF["sign"])
        assert tb.m.rouse == r
        t.reply(P["sign"], P["office"], "P", f"[rouse:{r}]\n" + rules_reply(tb.m.world, "P"))
        t.referee()
        assert t.referee() == []  # nothing owed twice
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.done
    end = t.branch("TABLE")[-1]
    revealed = arbor.verify_end(end)
    assert arbor.seal_hash(revealed) in t.branch("TABLE")[0]
    tape = tb.tape("T")
    m, problems = Match.replay(json.loads(json.dumps(tape)))
    assert problems == [] and state_hash(m.world) in end


def _drive_server(seal, texts):
    """The match server's way: the same texts, in the same order, straight to submit."""
    m = Match(seal["seed"], seal["mode"], {s: v["kind"] for s, v in seal["seats"].items()},
              seal["rouses"], rules=seal["rules"])
    for seat, text in texts:
        try:
            m.submit(seat, text)
        except Exception:
            pass
    return m


@given(data=st.data(), seed=st.integers(0, 2**32 - 1), mode=st.sampled_from(["race", "sandbox"]),
       hive=st.booleans())
def test_tree_play_equals_server_play(data, seed, mode, hive):
    rouses = data.draw(st.integers(1, MAX_ROUSES))
    seats = {"P": P, "H": H if hive else {"kind": "rules"}} if data.draw(st.booleans()) else {"P": P}
    if "H" not in seats and data.draw(st.booleans()):
        seats = {"H": H}
    seal = _seal(seed, seats, mode, rouses, "5.3")
    t = Tree(arbor.plant(seal, REF))
    minds = [s for s, v in seats.items() if v["kind"] == "mind"]
    fed = []  # what the server path sees: (seat, text without the tag), only well-addressed ones
    for _ in range(rouses * 4 + 4):
        tb = arbor.fold(t.events, REF["sign"])
        if tb.m.done:
            break
        seat = data.draw(st.sampled_from(minds))
        spec = seats[seat]
        w = tb.m.world
        body = data.draw(st.one_of(st.just(rules_reply(w, seat)), st.just(rules_reply(w, seat)),
                                   st.builds(lambda d: reply(w, d), st.data()) if seat == "P" else
                                   st.just(rules_reply(w, seat)), GARBAGE))
        kind = data.draw(st.sampled_from(["good", "good", "good", "stale", "untagged", "kibitz"]))
        if kind == "kibitz":
            t.reply("NOSY/X@9999", spec["office"], seat, f"[rouse:{tb.m.rouse}]\n{body}")
        elif kind == "untagged":
            t.reply(spec["sign"], spec["office"], seat, body)
        elif kind == "stale":
            n = tb.m.rouse + data.draw(st.sampled_from([-1, 1, 7]))
            t.reply(spec["sign"], spec["office"], seat, f"[rouse:{n}]\n{body}")
        else:
            t.reply(spec["sign"], spec["office"], seat, f"[rouse:{tb.m.rouse}]\n{body}")
            fed.append((seat, body.strip("\n")))
        if data.draw(st.booleans()):  # the referee is late as often as not
            t.referee()
            assert t.referee() == []
    t.referee()
    tb = arbor.fold(t.events, REF["sign"])
    direct = _drive_server(seal, fed)
    assert state_hash(tb.m.world) == state_hash(direct.world)
    assert tb.m.rouse == direct.rouse
    # referee replies never steer the fold
    seat_only = [e for e in t.events
                 if arbor.normalize([e])[0][1]["kind"] == "plant" or arbor.normalize([e])[0][1]["from"] != REF["sign"]]
    assert state_hash(arbor.fold(seat_only, REF["sign"]).m.world) == state_hash(tb.m.world)
    # the folded tape is an ordinary tape
    tape = json.loads(json.dumps(tb.tape("T")))
    m, problems = Match.replay(tape)
    assert problems == []
    # every mind reply on the tape carries the tree event it came from
    eids = {e[0] for e in t.events}
    assert all(r["eid"] in eids for r in tape["replies"] if seats[r["seat"]]["kind"] == "mind")
    # each seat's branch carries only the referee's words for that seat
    for s in minds:
        for c in t.branch(s):
            k = arbor._key_of(c)
            assert k is None or k.split("|")[0] in ("report", "ack", "refused", "over")
            assert k is None or not k.startswith("report|") or k.split("|")[1] == s


def test_the_end_reveals_a_seal_that_matches():
    seal = _seal(31, {"P": P}, rouses=1)
    t = Tree(arbor.plant(seal, REF))
    tb = arbor.fold(t.events, REF["sign"])
    t.reply(P["sign"], P["office"], "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))
    t.referee()
    assert arbor.verify_end(t.branch("TABLE")[-1]) == seal
    assert t.branch("P")[-1].startswith(arbor.MARK + "over|P")


def test_odd_events_never_brick_the_referee():
    seal = _seal(7, {"P": P}, rouses=2)
    t = Tree(arbor.plant(seal, REF))
    t.add({"kind": "reply", "from": P["sign"], "office": P["office"], "branch": "P", "content": None})
    t.reply(P["sign"], P["office"], "P", "[rouse:" + "9" * 5000 + "]\nD1 → home")
    t.reply(P["sign"], P["office"], "P", "[rouse:０]\nD1 → home")  # fullwidth digit: not a tag
    t.events.append(["not-an-id", {"e": "{not json"}])
    t.events.append(["1796999999999-0", ["e", json.dumps({"kind": "reply", "from": "X", "branch": "P"})]])
    acts = t.referee()
    assert [a["content"].split("\n", 1)[0] for a in acts] == [
        f"{arbor.MARK}refused|{e[0]}⟧" for e in t.events[1:4]]
    assert t.referee() == []
    assert arbor.fold(t.events, REF["sign"]).m.rouse == 0


def test_bad_tables_are_refused_at_the_seal():
    import pytest
    for seats in ({}, {"Q": P}, {"P": {"kind": "rules"}}, {"P": {"kind": "mind"}}, {"P": P | {"kind": "ghost"}}):
        with pytest.raises(ValueError):
            arbor.make_seal(7, seats=seats)
    for n in (0, 10**6):
        with pytest.raises(ValueError):
            arbor.make_seal(7, rouses=n, seats={"P": P})
    with pytest.raises(ValueError):
        arbor.plant(_seal(7, {"P": P | {"sign": REF["sign"]}}), REF)


def test_cli_plant_and_tick(tmp_path, capsys):
    from sn5.cli import main
    assert main(["arbor", "plant", "--seed", "7", "--rouses", "1", "--seat", f"P={P['office']}:{P['sign']}",
                 "--referee", f"{REF['office']}:{REF['sign']}"]) == 0
    plant = json.loads(capsys.readouterr().out)
    t = Tree(plant)
    tb = arbor.fold(t.events, REF["sign"])
    t.reply(P["sign"], P["office"], "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))
    log = tmp_path / "log.json"
    log.write_text(json.dumps(t.events))
    assert main(["arbor", "tick", str(log), "--tree", "T", "--referee", f"{REF['office']}:{REF['sign']}",
                 "--tape", str(tmp_path / "tape.json")]) == 0
    acts = json.loads(capsys.readouterr().out)
    assert {a["branch"] for a in acts} == {"P", "TABLE"}
    m, problems = Match.replay(json.loads((tmp_path / "tape.json").read_text()))
    assert problems == [] and m.done
    import pytest
    with pytest.raises(SystemExit):
        main(["arbor", "plant", "--referee", "o:S"])


def test_the_hands_open_when_the_match_ends():
    seal = _seal(7, {"P": P, "H": H}, rouses=1, rules="5.3")
    t = Tree(arbor.plant(seal, REF))
    tb = arbor.fold(t.events, REF["sign"])
    t.reply(P["sign"], P["office"], "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))
    assert not [a for a in t.referee() if a["do"] == "grow"]  # fog holds during play
    t.reply(H["sign"], H["office"], "H", "[rouse:0]\n" + rules_reply(tb.m.world, "H"))
    grows = [(a["branch"], a["office"]) for a in t.referee() if a["do"] == "grow"]
    assert grows == [("H", P["office"]), ("P", H["office"])]
    assert "hands are open" in t.branch("TABLE")[-1]
    assert t.referee() == []


def test_a_silent_seat_lapses_to_the_rules_and_the_tape_says_so():
    seal = arbor.make_seal(7, "race", 3, {"P": P, "H": H}, "5.3", salt="00" * 16, deadline_min=1)
    t = Tree(arbor.plant(seal, REF))
    t.referee(now=t.n + 1)  # the referee starts the clock
    assert t.branch("TABLE")[-1].startswith(arbor.MARK + "table|0")
    t0, minute = t.n, 60_000
    tb = arbor.fold(t.events, REF["sign"])
    t.reply(P["sign"], P["office"], "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))
    t.referee(now=t0 + 30_000)
    assert arbor.fold(t.events, REF["sign"]).m.rouse == 0  # not due yet: nothing lapses
    assert not any(a["branch"] == "TABLE" and "clock" in a["content"] for a in t.referee(now=t0 + 40_000))
    acts = t.referee(now=t0 + minute + 1)  # H went quiet: the clock mark lands past the deadline
    assert any("clock|0" in a["content"] for a in acts)
    t.referee(now=t0 + minute + 2)
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.rouse == 1
    assert t.branch("H")[-2].startswith(arbor.MARK + "lapse|H|0")
    # the late reply names a rouse that has gone
    t.reply(H["sign"], H["office"], "H", "[rouse:0]\n" + rules_reply(tb.m.world, "H"))
    assert t.referee(now=t.n)[0]["content"].startswith(arbor.MARK + "refused|")
    # nobody speaks again: each rouse opens when its report lands, and lapses on its own clock
    for _ in range(4):
        t.referee(now=t.n + minute + 5)
        t.referee(now=t.n + 1)
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.done
    tape = json.loads(json.dumps(tb.tape("T")))
    stand = [(r["rouse"], r["seat"]) for r in tape["replies"] if r.get("stand_in")]
    assert stand == [(0, "H"), (1, "H"), (1, "P"), (2, "H"), (2, "P")]
    lapses = [c for c in t.branch("P") if c.startswith(arbor.MARK + "lapse|P|")]
    assert len(lapses) == 2  # one notice per rouse, never a cascade
    m, problems = Match.replay(tape)
    assert problems == []
    assert t.referee(now=t.n + 10 * minute) == []


def test_a_clock_mark_that_lands_early_is_posted_again():
    """Clock skew: the referee thinks the deadline passed, the stream stamps the mark at it."""
    seal = arbor.make_seal(7, "race", 2, {"P": P}, "5.3", salt="00" * 16, deadline_min=1)
    t = Tree(arbor.plant(seal, REF))
    t.referee(now=t.n + 1)  # start
    due = t.n + 60_000
    acts = arbor.owed(t.events, REF, "T", now_ms=due + 10)
    assert [a["content"].split("\n", 1)[0] for a in acts] == [arbor.MARK + "clock|0|0⟧"]
    t.add({"kind": "reply", "from": REF["sign"], "office": REF["office"], "branch": "TABLE",
           "content": acts[0]["content"]}, at=due)  # landed exactly at the deadline: lapses nothing
    assert arbor.fold(t.events, REF["sign"]).m.rouse == 0
    again = arbor.owed(t.events, REF, "T", now_ms=due + 20)
    assert [a["content"].split("\n", 1)[0] for a in again] == [arbor.MARK + "clock|0|1⟧"]
    t.add({"kind": "reply", "from": REF["sign"], "office": REF["office"], "branch": "TABLE",
           "content": again[0]["content"]}, at=due + 1)
    assert arbor.fold(t.events, REF["sign"]).m.rouse == 1


def test_one_late_event_lapses_one_rouse_not_the_match():
    seal = arbor.make_seal(7, "race", 3, {"P": P}, "5.3", salt="00" * 16, deadline_min=1)
    t = Tree(arbor.plant(seal, REF))
    t.add({"kind": "reply", "from": "NOSY/X@9999", "office": "x", "branch": "TABLE", "content": "hi"},
          at=t.n + 10**8)  # before the clock starts, nothing lapses however late
    assert arbor.fold(t.events, REF["sign"]).m.rouse == 0
    t.referee(now=t.n + 1)  # start
    t.add({"kind": "reply", "from": "NOSY/X@9999", "office": "x", "branch": "TABLE", "content": "hi"},
          at=t.n + 10**8)
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.rouse == 1 and not tb.m.done


def test_a_seat_bound_by_office_survives_a_new_sign():
    """Some offices roll their sign or hand a seat to a successor mid-match."""
    seal = _seal(7, {"P": P | {"bind": "office"}, "H": H}, rouses=2)
    t = Tree(arbor.plant(seal, REF))
    assert "any sign it sends" in t.branch("TABLE")[0]
    tb = arbor.fold(t.events, REF["sign"])
    t.reply("PROBE/X@new1", P["office"], "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))
    t.reply("PROBE/X@new2", "elsewhere", "P", "[rouse:0]\n" + rules_reply(tb.m.world, "P"))  # wrong office
    t.reply(H["sign"], H["office"], "H", "[rouse:0]\n" + rules_reply(tb.m.world, "H"))
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.rouse == 1 and tb.kibitz == 1
    import pytest
    with pytest.raises(ValueError):
        arbor.make_seal(7, seats={"P": P | {"bind": "office"}, "H": H | {"office": P["office"]}})
    with pytest.raises(ValueError):
        arbor.plant(_seal(7, {"P": P | {"bind": "office", "office": REF["office"]}}), REF)
    for rules in ({"kind": "rules", "bind": "office"}, {"kind": "rules", "bind": "office", "office": "a"}):
        with pytest.raises(ValueError):
            arbor.make_seal(7, seats={"P": P, "H": rules})
    from sn5.cli import main
    with pytest.raises(SystemExit):
        main(["arbor", "plant", "--seat", "P=a:A/X@1", "--seat", "H=rules+office", "--referee", "o:S"])


@settings(max_examples=10, deadline=None)
@given(seed=st.integers(0, 2**32 - 1), hive=st.booleans())
def test_the_legend_comes_once_and_nothing_is_lost(seed, hive):
    """Legend once per match (BARD's note): every later report leaves out lines the seat has
    already been shown, and what the branch has shown so far always covers the full legend."""
    seats = {"P": P, "H": H} if hive else {"P": P}
    seal = _seal(seed, seats, rouses=3, rules=RULES)
    t = Tree(arbor.plant(seal, REF))
    sizes = {s: [] for s in seats}
    for r in range(3):
        tb = arbor.fold(t.events, REF["sign"])
        for s in seats:
            t.reply(seats[s]["sign"], seats[s]["office"], s, f"[rouse:{r}]\n" + rules_reply(tb.m.world, s))
        t.referee()
        tb = arbor.fold(t.events, REF["sign"])
        for s in seats:
            shown = [c for c in t.branch(s) if c.startswith(arbor.MARK + "report|") or c.startswith(arbor.MARK + "over|")]
            seen = set()
            for c in shown:
                seen.update(ln for ln in arbor.legend_lines(c) if "you were already shown on this branch" not in ln)
            assert set(arbor.legend_lines(tb.m.report(s))) <= seen
            last = shown[-1]
            sizes[s].append(len(last))
            first = set(arbor.legend_lines(shown[0]))
            assert not (set(arbor.legend_lines(last)) & first) or len(shown) == 1
            assert "you were already shown on this branch" in last or last.startswith(arbor.MARK + "over|")
    for s in seats:
        assert "{branch:reply|" not in t.branch(s)[-1]  # the over report asks for no orders


def test_a_slow_seat_keeps_its_own_clock():
    """Ambi: «afford» PROTEGE's slow engine. P has 1 min, H has 10: when both go quiet,
    P lapses at 1 min and the rouse waits on H, who can still reply in time."""
    seal = arbor.make_seal(7, "race", 2, {"P": P, "H": H | {"deadline_min": 10}}, "5.3",
                           salt="00" * 16, deadline_min=1)
    t = Tree(arbor.plant(seal, REF))
    t.referee(now=t.n + 1)
    assert "H 10 min, P 1 min" in t.branch("TABLE")[-1]
    t0, minute = t.n, 60_000
    t.referee(now=t0 + minute + 1)  # P outran its clock
    t.referee(now=t.n + 1)
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.rouse == 0 and "P" in tb.m.pending and "H" not in tb.m.pending
    assert t.branch("P")[-1].startswith(arbor.MARK + "lapse|P|0")
    t.reply(H["sign"], H["office"], "H", "[rouse:0]\n" + rules_reply(tb.m.world, "H"))
    t.referee(now=t0 + 5 * minute)
    tb = arbor.fold(t.events, REF["sign"])
    assert tb.m.rouse == 1
    tape = json.loads(json.dumps(tb.tape("T")))
    assert [(r["rouse"], r["seat"]) for r in tape["replies"] if r.get("stand_in")] == [(0, "P")]
    assert Match.replay(tape)[1] == []


@given(p=st.one_of(st.none(), st.integers(1, 30)), h=st.one_of(st.none(), st.integers(1, 30)),
       table=st.one_of(st.none(), st.integers(1, 30)), quiet_for=st.integers(0, 40))
def test_each_quiet_seat_lapses_on_its_own_clock(p, h, table, quiet_for):
    """Nobody replies for `quiet_for` minutes: exactly the seats whose clock ran out stood in."""
    seats = {"P": P | ({"deadline_min": p} if p else {}), "H": H | ({"deadline_min": h} if h else {})}
    seal = arbor.make_seal(7, "race", 2, seats, "5.3", salt="00" * 16, deadline_min=table)
    t = Tree(arbor.plant(seal, REF))
    t.referee(now=t.n + 1)
    t0 = t.n
    t.referee(now=t0 + quiet_for * 60_000 + 1)
    t.referee(now=t.n + 1)
    tb = arbor.fold(t.events, REF["sign"])
    clocks = {"P": p or table, "H": h or table}
    ran_out = {s for s, c in clocks.items() if c is not None and quiet_for >= c}
    if ran_out == {"P", "H"}:
        assert tb.m.rouse >= 1
    else:
        assert tb.m.rouse == 0 and set(tb.m.pending) == ran_out


def test_a_seat_clock_is_checked_at_the_seal():
    for bad in (0, 10081, 1.5, True, "60"):
        try:
            arbor.make_seal(7, "race", 2, {"P": P | {"deadline_min": bad}}, "5.3")
        except ValueError:
            continue
        raise AssertionError(f"deadline_min {bad!r} was let through")
