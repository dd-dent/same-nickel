"""Hooks step 1: course records, marks, and the closing offer (docs/v5-hooks.md).

{state:intensity|plain[0.8]|} Report and library only: none of this may move a replay.
"""

import json

from hypothesis import given, settings
from hypothesis import strategies as st

from sn5 import marks
from sn5.match import Match, state_hash
from sn5.seats import rules_reply


def _tape(name, seed=7, side="P", other="rules", won=True, h=300.0, rules="5.10"):
    seats = {side: "mind"} | ({("H" if side == "P" else "P"): other} if other != "nobody" else {})
    over = {"winner": side if won else ("H" if side == "P" else "P"), "by": "target", "t": h * 3600}
    return name, {"game": "same-nickel", "rules": rules, "seed": seed, "mode": "race", "seats": seats,
                  "summaries": [{"h": h, "over": over}]}


def _short(hooks, seats=None, shelf=None):
    m = Match(7, "race", seats or {"P": "mind"}, rouses=1, hooks=hooks, shelf=shelf, rules="5.10")
    return m


def test_records_take_the_fastest_mind_win_and_skip_code(tmp_path):
    tapes = [_tape("a", h=350), _tape("b", h=320), _tape("c", won=False, h=200),
             _tape("d-rules", h=100), _tape("e", h=300, rules="5.9")]
    rec = marks.records(tapes)[(7, "P", "race", "5.10", "rules")]
    assert rec["record"] == {"h": 320, "tape": "b"}
    assert rec["pace"] == {"h": 100, "tape": "d-rules"}
    assert rec["runs"] == 3  # a, b, c; the scripted tape is not a run


def test_course_is_keyed_by_the_other_seat():
    tapes = [_tape("a", other="rules", h=300), _tape("b", other="nobody", h=200)]
    r = marks.records(tapes)
    assert r[(7, "P", "race", "5.10", "rules")]["record"]["h"] == 300
    assert r[(7, "P", "race", "5.10", "nobody")]["record"]["h"] == 200


@settings(max_examples=60, deadline=None)
@given(st.lists(st.tuples(st.booleans(), st.floats(50, 500), st.booleans()), min_size=1, max_size=8),
       st.floats(50, 500))
def test_a_slower_run_never_moves_a_record(rows, slow_extra):
    tapes = [_tape(f"t{i}{'-rules' if code else ''}", won=won, h=h) for i, (won, h, code) in enumerate(rows)]
    before = marks.records(tapes)
    k = (7, "P", "race", "5.10", "rules")
    best = before.get(k, {}).get("record")
    if best is None:
        return
    after = marks.records(tapes + [_tape("zz", h=best["h"] + slow_extra)])
    assert after[k]["record"] == best


def test_course_line_shows_at_rouse_0_only_with_hooks(tmp_path):
    name, t = _tape("01-x", h=345)
    (tmp_path / f"{name}.json").write_text(json.dumps(t))
    m = _short(True, {"P": "mind", "H": "rules"}, shelf=tmp_path)
    rep = m.report("P").split("\n")
    line = [x for x in rep if x.startswith("&course|")]
    assert line == ["&course|seed 7, probe, race, rules 5.10|record h345|"]
    assert rep.index(line[0]) == next(i for i, x in enumerate(rep) if x.startswith("&status:goal|")) + 1
    assert not any(x.startswith("&course|") for x in _short(False, {"P": "mind", "H": "rules"}).report("P").split("\n"))


def test_an_empty_course_says_so(tmp_path):
    m = _short(True, shelf=tmp_path)
    assert "&course|seed 7, probe, race, rules 5.10|no record yet: no mind has won this course|" in m.report("P")


def test_hooks_never_move_a_replay(tmp_path):
    a, b = _short(True, shelf=tmp_path), _short(False)
    for m in (a, b):
        m.submit("P", rules_reply(m.world, "P"))
    assert a.done and b.done
    assert state_hash(a.world) == state_hash(b.world) and a.summaries == b.summaries
    tape = a.to_tape()
    assert tape["hooks"] is True and "course" in tape
    r, problems = Match.replay(json.loads(json.dumps(tape)))
    assert not problems and r.hooks and r.course == a.course
    assert "hooks" not in b.to_tape()


def test_close_and_offer_after_the_whistle(tmp_path):
    m = _short(True, {"P": "mind", "H": "rules"}, shelf=tmp_path)
    m.submit("P", rules_reply(m.world, "P"))
    rep = m.report("P").split("\n")
    assert rep[0] == "{branch:close|the match is over}"
    assert "&close|time ran out at h24|nobody reached the target|" in rep
    assert "&offer|run this course again?|same seed, same side, same table: `sn5 rematch <this match file> <a new file> --seat P`|" in rep
    assert not any("hive" in x for x in rep if x.startswith(("&course", "&close", "&record", "&offer")))
    st_ = m.status("P")
    assert st_["close"] and st_["close"][0] == "{branch:close|the match is over}"
    bare = _short(False)
    bare.submit("P", rules_reply(bare.world, "P"))
    assert "close" not in bare.status("P") and "{branch:close" not in bare.report("P")


def test_rematch_seats_the_same_course(tmp_path, monkeypatch, capsys):
    from sn5.cli import main
    monkeypatch.setenv("SN5_SHELF", str(tmp_path / "shelf"))
    (tmp_path / "shelf").mkdir()
    old, new = tmp_path / "a.json", tmp_path / "b.json"
    assert main(["new", str(old), "--seed", "11", "--hive", "--vs-rules", "--rouses", "2"]) == 0
    assert main(["rematch", str(old), str(new), "--seat", "H"]) == 0
    a, b = json.loads(old.read_text()), json.loads(new.read_text())
    for k in ("seed", "mode", "seats", "rouses", "rules", "hooks", "ghost"):
        assert a[k] == b[k], k
    assert main(["rematch", str(old), str(new)]) == 1  # never overwrites a match
    assert main(["rematch", str(tmp_path / "nope.json"), str(tmp_path / "c.json")]) == 1


def test_a_sandbox_close_lists_no_win_marks(tmp_path):
    m = Match(31, "sandbox", {"P": "mind"}, rouses=1, hooks=True, shelf=tmp_path, rules="5.10")
    m.submit("P", rules_reply(m.world, "P"))
    rep = m.report("P")
    assert "&close|the sandbox closed at h24|" in rep and "still open" not in rep


def test_record_words(tmp_path):
    m = _short(True, shelf=tmp_path)
    m.submit("P", rules_reply(m.world, "P"))
    w = m.world
    w.over = {"winner": "P", "by": "target", "t": 300 * 3600}
    c = marks.course(7, "P", "race", "5.10", "nobody")
    for rec, want in ((None, "&record|first record on this course|h300|"),
                      ({"h": 320, "tape": "x"}, "&record|record broken|you h300, the old record h320|"),
                      ({"h": 280, "tape": "x"}, "&record|record h280 stands|you h300, 20 h behind it|"),
                      ({"h": 300, "tape": "x"}, "&record|record h300 stands|you h300, level with it|"),
                      ({"h": 300.3, "tape": "x"}, "&record|record h300 stands|you h300, level with it|")):
        lines = marks.close_lines(w, "P", {"course": c, "record": rec, "pace": None, "runs": 1}, None)
        assert want in lines, lines
        assert not any(x.startswith("&offer") for x in lines)


def test_marks_on_a_shelf_tape_are_pure():
    path = marks.shelf_dir() / "56-r510-seed7-race-sonnet.json"
    tape = json.loads(path.read_text())
    got, problems = marks.marks(tape)
    assert not problems
    assert got["P"]["marks_v"] == marks.MARKS_V
    assert got["P"]["earned"] == ["Nobody fell", "Good heart"]
    assert got == marks.marks(tape)[0]  # the same tape, the same marks, whatever else is on the shelf


# -- hooks step 2: the ghost
def _shelf_with(tmp_path, summaries, name="01-x"):
    t = {"game": "same-nickel", "rules": "5.10", "seed": 7, "mode": "race", "seats": {"P": "mind"},
         "summaries": summaries}
    (tmp_path / f"{name}.json").write_text(json.dumps(t))


def test_ghost_speaks_from_rouse_1_and_only_banked_tonnes(tmp_path):
    _shelf_with(tmp_path, [{"h": 24.0, "ni_t": 30.0, "hive_bank_t": 9.0}, {"h": 48.0, "ni_t": 90.0},
                           {"h": 72.0, "ni_t": 1250.0, "over": {"winner": "P", "by": "target", "t": 60 * 3600}}])
    m = Match(7, "race", {"P": "mind"}, rouses=5, hooks=True, shelf=tmp_path, ghost=True, rules="5.10")
    assert "&ghost" not in m.report("P")  # rouse 0 is the course line's
    m.submit("P", rules_reply(m.world, "P"))
    line = next(x for x in m.report("P").split("\n") if x.startswith("&ghost"))
    assert line.startswith("&ghost|the record run had 30.0 t banked by h24|you have ")
    assert "9.0" not in line
    m.submit("P", rules_reply(m.world, "P"))
    m.submit("P", rules_reply(m.world, "P"))
    assert "&ghost|the record run was done by h60|you have " in m.report("P")
    assert " t to go|" in m.report("P")
    assert m.to_tape()["course"]["P"]["ghost"][0] == [24.0, 30.0]  # what the seat was shown rides in the tape


def test_no_ghost_and_no_record_mean_no_line(tmp_path):
    _shelf_with(tmp_path, [{"h": 24.0, "ni_t": 30.0}, {"h": 48.0, "ni_t": 1250.0,
                                                       "over": {"winner": "P", "by": "target", "t": 40 * 3600}}])
    m = Match(7, "race", {"P": "mind"}, rouses=3, hooks=True, shelf=tmp_path, ghost=False, rules="5.10")
    m.submit("P", rules_reply(m.world, "P"))
    assert "&ghost" not in m.report("P") and "ghost" not in m.course["P"]
    empty = tmp_path / "empty"
    empty.mkdir()
    m2 = Match(7, "race", {"P": "mind"}, rouses=3, hooks=True, shelf=empty, ghost=True, rules="5.10")
    m2.submit("P", rules_reply(m2.world, "P"))
    assert "&ghost" not in m2.report("P")


def test_rematch_keeps_the_ghost_setting_without_a_record(tmp_path, monkeypatch):
    from sn5.cli import main
    monkeypatch.setenv("SN5_SHELF", str(tmp_path / "shelf"))
    (tmp_path / "shelf").mkdir()
    for flag, want in ((["--ghost"], True), ([], False)):
        old, new = tmp_path / f"a{want}.json", tmp_path / f"b{want}.json"
        assert main(["new", str(old), "--seed", "7", "--rouses", "2"] + flag) == 0
        assert main(["rematch", str(old), str(new)]) == 0
        assert json.loads(new.read_text())["ghost"] is want


@given(st.integers(min_value=0, max_value=2**31))
def test_next_course_is_always_a_different_course_on_the_ring(seed):
    nxt = marks.next_course(seed)
    assert nxt in marks.COURSES and nxt != seed


def test_the_ring_walks_every_course():
    seen, s = [], marks.COURSES[0]
    for _ in marks.COURSES:
        seen.append(s)
        s = marks.next_course(s)
    assert sorted(seen) == sorted(marks.COURSES) and s == marks.COURSES[0]


def test_close_offers_a_new_course_too(tmp_path):
    m = _short(True, {"P": "mind", "H": "rules"}, shelf=tmp_path)
    m.submit("P", rules_reply(m.world, "P"))
    rep = m.report("P").split("\n")
    i = rep.index("&offer|run this course again?|same seed, same side, same table: "
                  "`sn5 rematch <this match file> <a new file> --seat P`|")
    assert rep[i + 1] == (f"&offer|or a new course?|seed {marks.next_course(7)}, same side, same table, "
                          "a different sky: `sn5 rematch <this match file> <a new file> --seat P --new-course`|")
    assert "hive" not in rep[i + 1]


def test_rematch_new_course_moves_only_the_seed(tmp_path, monkeypatch):
    from sn5.cli import main
    monkeypatch.setenv("SN5_SHELF", str(tmp_path / "shelf"))
    (tmp_path / "shelf").mkdir()
    old, new = tmp_path / "a.json", tmp_path / "b.json"
    assert main(["new", str(old), "--seed", "404", "--vs-rules", "--rouses", "2"]) == 0
    assert main(["rematch", str(old), str(new), "--seat", "P", "--new-course"]) == 0
    a, b = json.loads(old.read_text()), json.loads(new.read_text())
    assert b["seed"] == marks.next_course(404) != a["seed"]
    for k in ("mode", "seats", "rouses", "rules", "hooks", "ghost"):
        assert a[k] == b[k], k
    assert b["course"]["P"]["course"]["seed"] == b["seed"]


def test_rematch_sees_the_seats_own_earlier_wins(tmp_path, monkeypatch):
    """Round 10: a rematch's close said "first record on this course" right after the seat's
    own win there, because the shelf held only the repo's tapes. The seat's directory counts too."""
    from sn5.cli import main
    monkeypatch.setenv("SN5_SHELF", str(tmp_path / "shelf"))
    (tmp_path / "shelf").mkdir()
    play = tmp_path / "play"
    play.mkdir()
    old, new = play / "m1.json", play / "m2.json"
    assert main(["new", str(old), "--seed", "7", "--vs-rules", "--rouses", "2"]) == 0
    rules = json.loads(old.read_text())["rules"]
    name, won = _tape("earlier", seed=7, h=250.0, rules=rules)
    (play / "earlier.json").write_text(json.dumps(won | {"rouses": 20}))
    assert main(["rematch", str(old), str(new), "--seat", "P"]) == 0
    st_ = json.loads(new.read_text())["course"]["P"]
    assert st_["record"] == {"h": 250, "tape": "play/earlier"} and st_["runs"] == 1


_ftape = st.builds(
    lambda seed, side, won, h, done, rouses_key: _tape("x", seed=seed, side=side, won=won, h=h)[1]
    | ({"rouses": 20} if rouses_key else {})
    | ({} if done else {"summaries": [{"h": h, "over": None}]}),
    st.sampled_from([7, 404]), st.sampled_from(["P", "H"]), st.booleans(),
    st.floats(min_value=100, max_value=480).map(round), st.booleans(), st.booleans())


@settings(max_examples=60, deadline=None)
@given(own=st.lists(_ftape, max_size=6), repo=st.lists(_ftape, max_size=4))
def test_shelf_with_counts_only_finished_own_matches_and_never_hides_them(tmp_path_factory, own, repo):
    root, play = tmp_path_factory.mktemp("shelf"), tmp_path_factory.mktemp("play")
    for i, t in enumerate(repo):
        (root / f"t{i}.json").write_text(json.dumps(t))
    for i, t in enumerate(own):
        (play / f"t{i}.json").write_text(json.dumps(t))  # same stems as the repo's: must not collide
    got = marks.shelf_with(play, root)
    names = [n for n, _ in got]
    assert len(names) == len(set(names))
    assert len(got) == len(repo) + sum(marks.finished(t) for t in own)
    assert marks.shelf_with(root, root) == marks.shelf(root)  # the repo dir adds nothing to itself
    key = (7, "P", "race", "5.10", "rules")
    want = [t["summaries"][-1]["h"] for t in repo + [t for t in own if marks.finished(t)]
            if t["seed"] == 7 and "P" in t["seats"] and t["seats"]["P"] == "mind"
            and (t["summaries"][-1].get("over") or {}).get("winner") == "P"]
    rec = marks.records(got).get(key)
    assert (rec["record"]["h"] if rec and rec["record"] else None) == (min(want) if want else None)
