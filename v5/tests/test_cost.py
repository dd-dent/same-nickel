"""What a match cost: a sidecar read off transcripts. The tape never hears of it."""

import json

import pytest
from hypothesis import given
from hypothesis import strategies as st
from sn5 import arbor, bucket, cli, cost, marks
from sn5.server import MatchServer

MID = "20261212T1140Z-0a7fa726"
REF = {"sign": "TRELLIS/SAME-NICKEL@1837", "office": "same-nickel"}


def line(mid, out=5, tool=None, side=True, model="m-one", at="2026-12-23T00:00:00Z", cwd="/w", **u):
    usage = {"input_tokens": 2, "output_tokens": out, "cache_read_input_tokens": 100,
             "cache_creation_input_tokens": 10} | u
    content = [{"type": "tool_use", "id": f"t-{mid}-{tool}", "name": "Bash", "input": {"command": tool}}] if tool else []
    return json.dumps({"type": "assistant", "isSidechain": side, "timestamp": at, "cwd": cwd,
                       "message": {"id": mid, "model": model, "usage": usage, "content": content}})


def test_a_call_split_over_lines_counts_once():
    got = cost.total(cost.calls([line("a", out=1), line("a", out=40), line("b", out=3), "{half a li", "[]", "3"]))
    assert got == {"m-one": {"calls": 2, "input": 4, "output": 43, "cache_read": 200, "cache_write": 20}}


call = st.tuples(st.integers(0, 10**6), st.integers(0, 10**7), st.integers(0, 10**6), st.sampled_from(["m1", "m2"]))


@given(st.lists(call, max_size=12), st.data())
def test_total_is_blind_to_how_calls_are_split_or_repeated(cs, data):
    """However many lines a call spans, and however stale the output count on the early ones."""
    ls = []
    for i, (out, cr, cw, model) in enumerate(cs):
        for _ in range(data.draw(st.integers(0, 2))):
            ls.append(line(f"c{i}", out=data.draw(st.integers(0, out)), model=model,
                           cache_read_input_tokens=cr, cache_creation_input_tokens=cw))
        ls.append(line(f"c{i}", out=out, model=model, cache_read_input_tokens=cr, cache_creation_input_tokens=cw))
    got = cost.total(cost.calls(ls))
    for k, i in (("output", 0), ("cache_read", 1), ("cache_write", 2)):
        assert sum(t[k] for t in got.values()) == sum(c[i] for c in cs)
    assert sum(t["calls"] for t in got.values()) == len(cs)


def seat_lines(seat, n=3, side=True, mid=MID):
    return ([line(f"{seat}0", tool="cat brief.md", side=side)]
            + [line(f"{seat}{i}", tool=f"cat > r <<E\nD1\nE\nuv run sn5 bucket reply {mid} r --seat {seat} && "
                                       f"uv run sn5 bucket wait {mid} --seat {seat}", side=side) for i in range(1, n)]
            + [line(f"{seat}z", side=side)])


def test_each_seat_is_whoever_sent_its_replies():
    main = [line("m0", side=False, tool=f"uv run sn5 bucket referee {MID} --referee a:b"),
            line("m1", side=False, tool=f"uv run sn5 bucket read {MID} --seat P"),  # peeked, never played
            line("m2", side=False, tool="git status")]
    ts = [main, seat_lines("P", 3), seat_lines("H", 5)]
    p, h, r = (cost.measure(ts, MID, x) for x in ("P", "H", "referee"))
    assert (p["models"]["m-one"]["calls"], h["models"]["m-one"]["calls"], r["models"]) == (4, 6, {})
    assert (p["basis"], r["basis"]) == ("whole", "program")
    ticks = [[line("a", tool=f"uv run sn5 bucket tick {MID} --referee a:b"), line("b", tool="ls")]]
    r = cost.measure(ticks, MID, "referee")
    assert r["basis"] == "commands" and r["models"]["m-one"]["calls"] == 1
    assert cost.measure(ts, "20261212T1140Z-ffffffff", "P") is None


def test_a_seat_with_other_work_is_measured_over_its_window():
    main = seat_lines("P", 4, side=False)
    r = cost.measure([main], MID, "P")
    assert r["basis"] == "window" and r["models"]["m-one"]["calls"] == 3  # neither the briefing nor the goodbye
    two = seat_lines("P", 3) + seat_lines("P", 3, mid="20261212T1140Z-ffffffff")
    assert cost.measure([two], MID, "P")["basis"] == "window"


@pytest.mark.parametrize("cmd,hit", [
    ("cd /g && uv run sn5 reply r/a/match.json x.txt", True),
    ("uv run sn5 reply /g/r/a/match.json x.txt --seat P", True),
    ("uv run sn5 reply r/a/match.json x.txt --seat P", False),   # from /w, another file
    ("cd /g/r/b && uv run sn5 reply match.json x.txt", False),   # the seat next door
    ("cd /g && uv run sn5 reply r/a/match.json x.txt --seat H", False),
])
def test_local_matches_are_told_apart_by_path(cmd, hit):
    assert (cost.measure([[line("a", tool=cmd)]], "/g/r/a/match.json", "P") is not None) is hit


@pytest.mark.parametrize("cmd,seats", [
    ("sn5 bucket reply {m} r.txt \\\n  --seat H", "H"),
    ("sn5 bucket reply {m} r.txt 2>&1 --seat H | tail -3", "H"),
    ("cd /x && RS=1 uv run -q --extra bucket sn5 bucket reply '{m}' r --seat=H; ls", "H"),
    ("$RS sn5 bucket reply {m} r --seat H", "H"),
    ("cat > r <<'E'\nit's D1 (odd\nE\nuv run sn5 bucket reply {m} r --seat H", "H"),
    ("sn5 bucket reply {m} r.txt", ""),                                    # refused by the CLI: no seat
    ("cat > brief.md <<E\nuv run sn5 bucket reply {m} r --seat P\nE", ""),  # writing about it
    ("grep -r 'sn5 bucket reply {m}' . ; echo sn5 bucket reply {m} r --seat P", ""),
])
def test_only_a_command_that_ran_makes_a_seat(cmd, seats):
    ts = [[line("a", tool=cmd.format(m=MID))]]
    assert "".join(s for s in "HP" if cost.measure(ts, MID, s)) == seats


@given(st.text(alphabet="sn5 bucket reply'\"\\\n<>&|;()$E=", max_size=60))
def test_no_shell_line_breaks_the_reader(text):
    cost.measure([[line("a", tool=text or "x")]], MID, "P")


def test_one_transcript_playing_both_seats_is_counted_once():
    ts = [seat_lines("P", 3) + seat_lines("H", 3)]
    roles = {s: cost.measure(ts, MID, s) for s in "HP"}
    assert roles["P"]["shared"] == ["H", "P"] and roles["P"]["basis"] == "shared"
    got = cost.lines(roles, ["H", "P"])
    assert got[-1].startswith("&cost|total|8 calls|") and "shared by H and P, counted once" in got[0]


def test_a_new_match_at_an_old_path_starts_from_nothing():
    f = "/g/m1.json"
    old = [line("a", tool=f"sn5 reply {f} r", at="2026-12-23T01"), line("b", at="2026-12-23T02")]
    new = [line("c", tool=f"sn5 new {f}", at="2026-12-23T03"), line("d", tool=f"sn5 reply {f} r", at="2026-12-23T04")]
    assert cost.measure([old, new], f, "P")["models"]["m-one"]["calls"] == 2
    assert cost.measure([[line("z", at="2026-12-23T00")] + new], f, "P")["models"]["m-one"]["calls"] == 3


def test_the_receipt_never_shows_a_missing_seat_as_zero():
    ts = [seat_lines("P")]
    got = cost.lines({"P": cost.measure(ts, MID, "P")}, ["H", "P"], 8, referee=True)
    assert "&cost|H|not filed|" in got and "&cost|referee|not filed|" in got
    assert got[-1].startswith("&cost|total so far, without H and referee|4 calls|") and got[-1].endswith("8 rouses|")
    assert cost.lines({}, ["P"]) == ["&cost|P|not filed|"]


def fake_session(tmp_path, monkeypatch, **subs):
    d = tmp_path / "home" / "projects" / "-w"
    (d / "s1" / "subagents").mkdir(parents=True)
    (d / "s1.jsonl").write_text(line("main", side=False) + "\n")
    for name, ls in subs.items():
        (d / "s1" / "subagents" / f"agent-{name}.jsonl").write_text("\n".join(ls) + "\n")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "home"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s1")


def test_local_match_files_its_cost_beside_the_tape_and_the_tape_does_not_change(tmp_path, monkeypatch, capsys):
    f = tmp_path / "play" / "m1.json"
    f.parent.mkdir()
    assert cli.main(["new", str(f), "--rouses", "1", "--seed", "7"]) == 0
    before = f.read_bytes()
    reply = tmp_path / "r.txt"
    reply.write_text("furnace → start[fit]\n")

    def play():
        f.write_bytes(before)
        capsys.readouterr()
        assert cli.main(["reply", str(f), str(reply)]) == 0
        return f.read_bytes(), capsys.readouterr().out

    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    bare = play()
    side = f.parent / "costs" / "m1.json"
    assert not side.exists()
    fake_session(tmp_path, monkeypatch, a=[line("a", out=77, tool=f"uv run sn5 reply {f} r.txt")])
    assert play() == bare  # same tape bytes, same words to the seat
    assert json.loads(side.read_text())["roles"]["P"]["models"]["m-one"]["output"] == 77
    assert MatchServer(f.parent).match_list() == ["m1"]
    assert [n for n, _ in marks.shelf(f.parent)] == ["m1"]
    cli.main(["cost", str(f)])
    assert "&cost|P|m-one|1 calls|in 2|out 77|cache read 100|cache write 10|whole|" in capsys.readouterr().out


def test_a_cost_that_cannot_be_filed_does_not_break_the_game(tmp_path, monkeypatch, capsys):
    f = tmp_path / "m1.json"
    cli.main(["new", str(f), "--rouses", "1", "--seed", "7"])
    (tmp_path / "r.txt").write_text("furnace → start[fit]\n")
    monkeypatch.setattr(cost, "session_transcripts", lambda: 1 / 0)
    assert cli.main(["reply", str(f), str(tmp_path / "r.txt")]) == 0
    assert "cost not filed" in capsys.readouterr().err


def test_bucket_match_files_costs_outside_the_ledger(tmp_path, monkeypatch, capsys):
    w = bucket.MemWire()
    seal = arbor.make_seal(7, "race", 1, {"P": {"kind": "mind", "sign": "A/X", "office": "x"}, "H": {"kind": "rules"}})
    mid = bucket.plant(w, seal, REF, now_ms=w.now())
    bucket.tick(w, mid, REF)
    bucket.reply(w, mid, "P", "furnace → start[fit]\n", now_ms=w.now())
    fake_session(tmp_path, monkeypatch, p=seat_lines("P", mid=mid))
    monkeypatch.setattr(cli, "_wire", lambda: w)
    assert cli.main(["bucket", "referee", mid, "--referee", "same-nickel:" + REF["sign"], "--every", "0"]) == 0
    b = bucket.base(mid)
    kept = {p: v for p, v in w.files.items()}
    assert [p for p in kept if "/cost/" in p] == [f"{b}cost/referee.json"]  # the loop: a program
    assert cli.main(["bucket", "read", mid, "--seat", "P"]) == 0
    assert set(w.files) - set(kept) == {f"{b}cost/P.json"}
    assert all(w.files[p] == v for p, v in kept.items())
    assert bucket.tick(w, mid, REF)["wrote"] == 0  # the ledger still chains and owes nothing
    capsys.readouterr()
    cli.main(["bucket", "cost", mid])
    got = capsys.readouterr().out
    assert "&cost|P|m-one|4 calls|" in got and "&cost|referee|a program, no tokens|" in got and "&cost|H|" not in got


def test_a_kibitzer_is_filed_from_a_given_transcript(tmp_path, monkeypatch, capsys):
    tape = tmp_path / "tapes" / "9-x.json"
    tape.parent.mkdir()
    tape.write_text(json.dumps({"seats": {"P": "mind", "H": "rules"}, "summaries": [{}, {}]}))
    t = tmp_path / "k.jsonl"
    t.write_text(line("a") + "\n" + line("b") + "\n")
    cli.main(["cost", str(tape), "--transcript", str(t), "--role", "kibitzer-RILL"])
    got = capsys.readouterr().out
    assert "&cost|kibitzer-RILL|m-one|2 calls|" in got and "&cost|P|not filed|" in got
    assert (tmp_path / "costs" / "9-x.json").exists()
    with pytest.raises(SystemExit, match="role is"):
        cli.main(["cost", str(tape), "--transcript", str(t), "--role", "../P"])
