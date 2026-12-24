"""Play by bucket: the ledger is the stream, the tape stays the truth.

A MemWire stands in for the HF bucket. Seats drop reply files (good, stale,
untagged, signed by someone else, garbage bytes, overwritten before and after
landing), the referee ticks late or twice. Whatever happens, the tape folded
from the ledger must equal the server fed the same accepted replies in landing
order, replay clean, and the ledger must chain.
"""

import json

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from conftest import MAX_ROUSES
from sn5 import arbor, bucket
from sn5.match import Match, state_hash
from sn5.seats import rules_reply
from strategies import GARBAGE, reply

REF = {"sign": "REF/SAME-NICKEL@0000", "office": "same-nickel"}
P = {"kind": "mind", "office": "probe-office", "sign": "PROBE/X@1111"}
H = {"kind": "mind", "office": "hive-office", "sign": "HIVE/X@2222"}
HO = H | {"bind": "office"}  # any sign the hive office sends plays


def _seal(seed, seats, mode="race", rouses=3, rules="5.3", **kw):
    return arbor.make_seal(seed, mode, rouses, seats, rules, salt="00" * 16, **kw)


def _fold(w, mid):
    pages, _ = bucket.read_ledger(w, mid)
    return arbor.fold(bucket.events_of(pages), REF["sign"])


def _referee_paths(w):
    return {p for who, ps in w.puts if who == REF["sign"] for p in ps}


def test_a_whole_match_in_the_bucket():
    w = bucket.MemWire()
    seal = _seal(7, {"P": P, "H": H}, rouses=3)
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    assert '"seed"' not in bucket.hand(w, mid, "P") and "[rouse:0]" in bucket.hand(w, mid, "P")
    assert arbor.seal_hash(seal) in w.files[bucket.base(mid) + "table.md"][0].decode()
    for r in range(3):
        tb = _fold(w, mid)
        assert tb.m.rouse == r
        assert bucket.hand_rouse(bucket.hand(w, mid, "P")) == r
        bucket.reply(w, mid, "P", rules_reply(tb.m.world, "P"), sign=P["sign"])  # tag added for us
        bucket.tick(w, mid, REF, now_ms=w.now())
        assert bucket.hand_key(bucket.hand(w, mid, "P")).startswith("ack|")
        bucket.reply(w, mid, "H", f"[rouse:{r}]\n" + rules_reply(tb.m.world, "H"))  # no from: line
        bucket.tick(w, mid, REF, now_ms=w.now())
        assert bucket.tick(w, mid, REF, now_ms=w.now())["wrote"] == 0  # nothing owed twice
    tb = _fold(w, mid)
    assert tb.m.done and bucket.hand_rouse(bucket.hand(w, mid, "P")) is None
    tape = json.loads(w.files[bucket.base(mid) + "tape.json"][0])
    assert tape["via"]["transport"] == bucket.VIA and tape["via"]["match"] == mid
    m, problems = Match.replay(tape)
    assert problems == [] and state_hash(m.world) == state_hash(tb.m.world)
    assert all(p.startswith(bucket.base(mid)) and bucket.REF_PATHS.match(p[len(bucket.base(mid)):])
               for p in _referee_paths(w))


def _server_by_ledger(seal, pages):
    """The server's way, checked independently of the fold: each landed reply, in ledger
    order, signed by its seat and naming the open rouse, goes straight to submit."""
    m = Match(seal["seed"], seal["mode"], {s: v["kind"] for s, v in seal["seats"].items()},
              seal["rouses"], rules=seal["rules"])
    for pg in pages:
        for e in pg["events"]:
            if "src" not in e:
                continue
            ev = e["ev"]
            spec = seal["seats"].get(ev["branch"])
            if m.done or not spec or spec["kind"] != "mind":
                continue
            if spec.get("bind") == "office" and ev["office"] != spec["office"]:
                continue
            if spec.get("bind") != "office" and ev["from"] != spec["sign"]:
                continue
            lines = ev["content"].split("\n")
            tagged = [i for i, ln in enumerate(lines) if arbor.TAG.match(ln)]
            if not tagged or int(arbor.TAG.match(lines[tagged[0]]).group(1)) != m.rouse:
                continue
            try:
                m.submit(ev["branch"], "\n".join(ln for i, ln in enumerate(lines) if i != tagged[0]).strip("\n"))
            except Exception:
                pass
    return m


@settings(deadline=None)
@given(data=st.data(), seed=st.integers(0, 2**32 - 1), mode=st.sampled_from(["race", "sandbox"]))
def test_bucket_play_equals_server_play(data, seed, mode):
    rouses = data.draw(st.integers(1, MAX_ROUSES))
    seats = data.draw(st.sampled_from([{"P": P}, {"H": H}, {"P": P, "H": H}, {"P": P, "H": HO},
                                       {"P": P, "H": {"kind": "rules"}}]))
    seal = _seal(seed, seats, mode, rouses)
    w = bucket.MemWire()
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    b = bucket.base(mid)
    minds = sorted(s for s, v in seats.items() if v["kind"] == "mind")
    meant = {}  # in/ path -> the bytes a seat meant to play, as of landing
    for _ in range(rouses * 4 + 4):
        tb = _fold(w, mid)
        if tb.m.done:
            break
        seat = data.draw(st.sampled_from(minds))
        spec, wd = seats[seat], tb.m.world
        body = data.draw(st.one_of(st.just(rules_reply(wd, seat)),
                                   st.builds(lambda d: reply(wd, d), st.data()) if seat == "P"
                                   else st.just(rules_reply(wd, seat)), GARBAGE))
        kind = data.draw(st.sampled_from(["good", "good", "good", "nosign", "stale", "untagged",
                                          "kibitz", "bytes", "amend", "late-edit"]))
        name = f"{b}in/{seat}/f{len(w.files)}.md"
        tag = f"[rouse:{tb.m.rouse}]\n"
        sign = f"from: {spec['sign']}\n"
        landed = {e["src"]["path"]: e["src"]["sha256"]
                  for pg in bucket.read_ledger(w, mid)[0] for e in pg["events"] if "src" in e}
        if kind == "late-edit" and landed:
            # overwrite a file the referee already landed: the landed bytes stand
            name = data.draw(st.sampled_from(sorted(landed)))
            raw = f"{sign}{tag}{body}".encode()
        elif kind == "kibitz":
            raw = f"from: NOSY/X@9999\n{tag}{body}".encode()
        elif kind == "untagged":
            raw = f"{sign}{body}".encode()
        elif kind == "stale":
            raw = f"{sign}[rouse:{tb.m.rouse + data.draw(st.sampled_from([-1, 1, 7]))}]\n{body}".encode()
        elif kind == "bytes":
            raw = data.draw(st.binary(max_size=64))
        else:
            if kind == "amend":  # a first draft, overwritten before the referee lands it
                w.put({name: f"{sign}{tag}garbage draft"}, who=seat)
            raw = f"{'' if kind == 'nosign' else sign}{tag}{body}".encode()
        w.put({name: raw}, who=seat)
        if name not in landed:
            meant[name] = bucket._sha(raw)
        if data.draw(st.booleans()):  # the referee is late as often as not
            bucket.tick(w, mid, REF, now_ms=w.now())
            assert bucket.tick(w, mid, REF, now_ms=w.now())["wrote"] == 0
    bucket.tick(w, mid, REF, now_ms=w.now())
    pages, _ = bucket.read_ledger(w, mid)
    srcs = [e["src"] for pg in pages for e in pg["events"] if "src" in e]
    # every file landed once, with the bytes its seat last wrote before landing
    assert sorted(s["path"] for s in srcs) == sorted(meant)
    assert all(s["sha256"] == meant[s["path"]] for s in srcs)
    tb = arbor.fold(bucket.events_of(pages), REF["sign"])
    direct = _server_by_ledger(seal, pages)
    assert state_hash(tb.m.world) == state_hash(direct.world)
    assert tb.m.rouse == direct.rouse
    tape = json.loads(json.dumps(bucket.tape(pages, mid, REF["sign"])))
    m, problems = Match.replay(tape)
    assert problems == []
    # the referee wrote nothing under in/, only its own paths
    assert all(bucket.REF_PATHS.match(p[len(b):]) for p in _referee_paths(w))
    # every reply a sign-bound seat's fold dropped for its signature got one note saying so
    notes = [e["ev"]["content"].split("\n", 1)[0] for pg in pages for e in pg["events"]
             if e["ev"].get("from") == REF["sign"] and "dropped|" in (e["ev"].get("content") or "")]
    wrong = [e["eid"] for pg in pages for e in pg["events"] if "src" in e
             and seats[e["ev"]["branch"]].get("bind") != "office" and e["ev"]["from"] != seats[e["ev"]["branch"]]["sign"]]
    assert notes == [f"{arbor.MARK}dropped|{eid}⟧" for eid in wrong]


def test_ledger_chain_catches_tampering():
    w = bucket.MemWire()
    seal = _seal(5, {"P": P}, rouses=2)
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    b = bucket.base(mid)
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign=P["sign"])
    bucket.tick(w, mid, REF, now_ms=w.now())
    page1 = f"{b}log/000001.json"
    raw = w.files[page1][0]
    # an edit, a dropped page, a page out of sequence: each refuses the next tick
    for mutate in (lambda: w.files.__setitem__(page1, (raw.replace(b"rouse", b"rousE", 1), 0)),
                   lambda: w.files.pop(page1),
                   lambda: w.files.__setitem__(f"{b}log/000009.json", (raw, 0))):
        saved = dict(w.files)
        mutate()
        with pytest.raises(bucket.Broken):
            bucket.tick(w, mid, REF, now_ms=w.now())
        w.files = saved
    head = f"{b}log/head.json"
    for mutate in (lambda: w.files.pop(head),
                   lambda: w.files.__setitem__(head, (b'{"n": 1, "sha256": "00"}', 0))):
        saved = dict(w.files)
        mutate()
        with pytest.raises(bucket.Broken):
            bucket.tick(w, mid, REF, now_ms=w.now())
        w.files = saved
    bucket.tick(w, mid, REF, now_ms=w.now())  # untouched again: ticks fine


def test_overwrite_after_landing_changes_nothing():
    w = bucket.MemWire()
    seal = _seal(11, {"P": P, "H": H}, rouses=2)
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    tb = _fold(w, mid)
    path = bucket.reply(w, mid, "P", rules_reply(tb.m.world, "P"), sign=P["sign"])
    bucket.tick(w, mid, REF, now_ms=w.now())
    before = state_hash(_fold(w, mid).m.world)
    w.put({path: f"from: {P['sign']}\n[rouse:0]\nD1 → home\n"}, who="P")
    r = bucket.tick(w, mid, REF, now_ms=w.now())
    assert r["wrote"] == 0
    assert state_hash(_fold(w, mid).m.world) == before


def test_a_reply_that_beat_the_clock_counts():
    """The bucket's upload time decides, not when the referee got round to it."""
    w = bucket.MemWire()
    seal = _seal(3, {"P": P}, rouses=2, deadline_min=10)
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    bucket.tick(w, mid, REF, now_ms=w.now(), start=True)  # the clock starts
    opened = w.t
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign=P["sign"])  # in time
    late = opened + 3 * 60_000 * 10  # the referee wakes long after the deadline
    w.t = late
    bucket.tick(w, mid, REF, now_ms=late)
    tb = _fold(w, mid)
    assert tb.m.rouse == 1
    assert not any(str(e).startswith("lapse:") for e in tb.accepted["P"])


def test_a_quiet_seat_lapses():
    w = bucket.MemWire()
    seal = _seal(3, {"P": P}, rouses=2, deadline_min=10)
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    bucket.tick(w, mid, REF, now_ms=w.now(), start=True)
    w.t += 11 * 60_000
    bucket.tick(w, mid, REF, now_ms=w.t)  # posts the clock mark
    bucket.tick(w, mid, REF, now_ms=w.now())
    tb = _fold(w, mid)
    assert tb.m.rouse == 1 and tb.accepted["P"][0].startswith("lapse:")
    assert "rule seat played" in bucket.hand(w, mid, "P")


@settings(deadline=None, max_examples=50)
@given(st.lists(st.tuples(st.sampled_from(["P", "H", "Q", "p", "PP"]),
                          st.text(alphabet="abc./-_ ", max_size=12), st.binary(max_size=200)), max_size=8))
def test_odd_files_never_brick_the_referee(files):
    w = bucket.MemWire()
    mid = bucket.plant(w, _seal(9, {"P": P, "H": H}, rouses=2), REF, now_ms=w.now())
    b = bucket.base(mid)
    for seat, name, raw in files:
        w.put({f"{b}in/{seat}/{name}": raw}, who="x")
    bucket.tick(w, mid, REF, now_ms=w.now())
    assert bucket.tick(w, mid, REF, now_ms=w.now())["wrote"] == 0
    assert _fold(w, mid).m.rouse == 0


def test_a_folder_is_planted_once():
    w = bucket.MemWire()
    seal = _seal(1, {"P": P})
    bucket.plant(w, seal, REF, now_ms=1_797_000_000_000)
    with pytest.raises(ValueError):
        bucket.plant(w, seal, REF, now_ms=1_797_000_000_000)


def test_the_referee_must_be_the_planter():
    w = bucket.MemWire()
    mid = bucket.plant(w, _seal(2, {"P": P}), REF, now_ms=w.now())
    for other in ({"sign": "REF/SAME-NICKEL@0001", "office": "same-nickel"}, REF | {"office": "elsewhere"}):
        with pytest.raises(ValueError):
            bucket.tick(w, mid, other, now_ms=w.now())


def test_a_wrongly_signed_reply_gets_one_note():
    w = bucket.MemWire()
    mid = bucket.plant(w, _seal(2, {"P": P}), REF, now_ms=w.now())
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign="PROBE/X@1112")  # a typo
    bucket.tick(w, mid, REF, now_ms=w.now())
    h = bucket.hand(w, mid, "P")
    assert bucket.hand_key(h).startswith("dropped|") and "plays as PROBE/X@1111" in h
    assert bucket.moved(h, 0, first="") and not bucket.moved(h, 0, first=h)
    assert bucket.tick(w, mid, REF, now_ms=w.now())["wrote"] == 0
    assert _fold(w, mid).m.rouse == 0


def test_a_second_referee_is_caught_before_it_writes():
    class Racing(bucket.MemWire):
        raced = False

        def get_many(self, paths):
            got = super().get_many(paths)
            if any("/in/" in p for p in paths) and not self.raced:
                self.raced = True  # the other referee lands page 1 while this one reads
                b = paths[0].split("in/")[0]
                self.files[f"{b}log/000001.json"] = (b"{}", self.now())
            return got

    w = Racing()
    mid = bucket.plant(w, _seal(2, {"P": P}), REF, now_ms=w.now())
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign=P["sign"])
    before = dict(w.files)
    with pytest.raises(bucket.Broken):
        bucket.tick(w, mid, REF, now_ms=w.now())
    assert {p for p in w.files if p not in before} == {f"{bucket.base(mid)}log/000001.json"}


def test_the_referee_keeps_the_bucket_clock():
    """No now_ms: the referee stamps with the bucket host's clock, so a referee host clock
    years ahead (here: the real one, against a bucket set in 2023) lapses nobody early."""
    w = bucket.MemWire(t0=1_700_000_000_000)
    mid = bucket.plant(w, _seal(3, {"P": P}, rouses=2, deadline_min=10), REF, now_ms=w.now())
    bucket.tick(w, mid, REF, start=True)
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign=P["sign"])
    bucket.tick(w, mid, REF)
    tb = _fold(w, mid)
    assert tb.m.rouse == 1 and not tb.accepted["P"][0].startswith("lapse:")


def test_wait_sees_a_report_that_came_before_it_started():
    w = bucket.MemWire()
    mid = bucket.plant(w, _seal(2, {"P": P}, rouses=3), REF, now_ms=w.now())
    assert bucket.last_rouse_sent(w, mid, "P") is None
    assert bucket.moved(bucket.hand(w, mid, "P"), None)  # never replied: the hand is news
    bucket.reply(w, mid, "P", rules_reply(_fold(w, mid).m.world, "P"), sign=P["sign"])
    sent = bucket.last_rouse_sent(w, mid, "P")
    assert sent == 0 and not bucket.moved(bucket.hand(w, mid, "P"), sent)
    bucket.tick(w, mid, REF, now_ms=w.now())  # the report lands before the seat starts waiting
    h = bucket.hand(w, mid, "P")
    assert bucket.moved(h, sent, first=h)


def test_hfwire_speaks_the_bucket_api():
    from types import SimpleNamespace
    from datetime import datetime, timezone

    class Api:
        def __init__(self):
            self.store = {}

        def list_bucket_tree(self, bucket, prefix=None, recursive=None):
            yield SimpleNamespace(type="directory", path="x", uploaded_at=None)
            for p, (b, t) in sorted(self.store.items()):
                if p.startswith(prefix):
                    yield SimpleNamespace(type="file", path=p, uploaded_at=t)

        def download_bucket_files(self, bucket, files):
            for p, loc in files:
                open(loc, "wb").write(self.store[p][0])

        def batch_bucket_files(self, bucket, add):
            for b, p in add:
                self.store[p] = (b, datetime(2026, 12, 12, tzinfo=timezone.utc))

    w = bucket.HfWire(bucket="b/b", api=Api())
    w.put({"g/a.md": "hi", "g/b.md": b"yo"})
    assert w.list("g/") == [("g/a.md", 1797033600000), ("g/b.md", 1797033600000)]
    assert w.get_many(["g/a.md"]) == {"g/a.md": b"hi"} and w.get_many([]) == {}


def test_a_refusal_is_announced_on_top_of_the_hand():
    # chord match practice: the refusal sat under a 12 KB report and a files-only seat missed it
    w = bucket.MemWire()
    mid = bucket.plant(w, _seal(7, {"H": H}, rules="5.21"), REF, now_ms=w.now())
    assert bucket.NOTICE not in bucket.hand(w, mid, "H")
    w.put({f"{bucket.base(mid)}in/H/a.md": "[rouse:0]\n{state:hollow|Q-1[0.25]|}\n"})
    bucket.tick(w, mid, REF, now_ms=w.now())
    h = bucket.hand(w, mid, "H")
    assert h.startswith(bucket.NOTICE) and "&refused|" in h.split(bucket.SEP)[-1]
    assert bucket.hand_rouse(h) == 0 and bucket.hand_key(h).startswith("refused|")


def test_hive_legend_shows_whole_states():
    text = Match(7, "race", {"H": "mind"}, 3, rules="5.21").report("H")
    for shape in ("{state:weighted|hollow M-05[0.7]|}", "{state:weighted|foul NEST[0.5]|}",
                  "{state:weighted|stow M-05[0.5]|stow NEST[0.5]|}"):
        assert shape in text
        m = Match(7, "race", {"H": "mind"}, 3, rules="5.21")
        m.submit("H", "{state:intensity|dry run[0.5]|}\n" + shape)  # raises Refused if the legend misleads


def test_a_bucket_seat_can_still_read_its_whole_legend():
    """The chord match: a hand said "the earlier reports here have them" of a file overwritten each rouse."""
    said = ["⟦report|H|0⟧\nlegend: one thing about ice and shares and more\nlegend: two things about nickel, 1 slot now",
            f"⟦report|H|1⟧\nlegend: 1 legend line you were already shown is left out; {arbor.EARLIER}\n"
            "legend: two things about nickel, 1 slot now, and then some"]
    assert bucket._legend(said) == ["legend: one thing about ice and shares and more",
                                    "legend: two things about nickel, 1 slot now, and then some"]


def test_both_last_reports_say_who_won_and_why():
    from sn5.marks import result_line
    from sn5.match import Match
    m = Match(7, "race", {"P": "mind", "H": "mind"}, 1, rules="5.22")
    m.world.run_hours(3)
    m.world.over = {"winner": "P", "by": "target", "t": m.world.t}
    m.done = True
    assert m.report("P").startswith("&status:result|you won|")
    lost = m.report("H").split("\n")[0]
    assert lost.startswith("&status:result|you lost|something else in this field reached its own target first")
    assert "probe" not in lost and "RING" not in lost
    m.world.over = None
    assert "nobody reached the target" in result_line(m.world, "H")
