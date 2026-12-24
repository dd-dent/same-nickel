"""sn5: the game without a page.

    sn5 new match.json [--seed N] [--mode race|sandbox] [--rules] [--hive] [--vs-rules] [--bare] [--ghost] [--no-feedback-line]
    sn5 report match.json              # the probe's report and reply shape
    sn5 reply match.json reply.txt     # a CHOFF reply ("-" reads stdin)
    sn5 rules match.json               # let the rules answer this rouse
    sn5 status match.json
    sn5 verify tapes/*.json            # replay and compare
    sn5 stream tape.json [--every 600] # spectator JSON lines on stdout
    sn5 selftest                       # determinism, parser, every tape
    sn5 rematch old.json new.json      # the same course again: seed, mode, seats, rules
    sn5 rematch old.json new.json --new-course   # the next seed on the course ring instead
    sn5 records [--rules R]            # each course's record and pace, from the tape shelf
    sn5 marks tapes/X.json             # the marks each seat earned on a tape
    sn5 arbor plant --seed N --seat P=OFFICE:SIGN --referee OFFICE:SIGN   # plant params
    sn5 arbor tick log.json --tree ID --referee OFFICE:SIGN [--tape out.json]  # owed replies
    sn5 bucket plant --seed N --seat P=OFFICE:SIGN --referee OFFICE:SIGN   # a match folder in the bucket
    sn5 bucket tick|referee MATCH --referee OFFICE:SIGN [--start] [--every S]  # one pass, or a loop
    sn5 bucket read|wait MATCH --seat P            # your hand; wait blocks until it moves
    sn5 bucket reply MATCH --seat P --from SIGN orders.txt   # "-" reads stdin
    sn5 bucket cost MATCH [--file]                 # tokens by seat; --file measures and files first
    sn5 cost match.json [--file]       # the same for a local match (docs/v5-cost.md)
    sn5 chatter tape.json [--backend cli|api|dry] [--check]
                                       # the crew's gossip, a sidecar in chatter/
"""

import argparse
import json
import secrets
import sys
from pathlib import Path

from .match import Match
from .seats import rules_reply
from .server import MatchServer


def _open(path):
    p = Path(path)
    return MatchServer(p.parent if str(p.parent) else "."), p.stem


def cmd_new(a):
    srv, mid = _open(a.file)
    seat = "H" if a.hive else "P"
    seats = {seat: "rules" if a.rules else "mind"}
    if a.vs_rules:  # both animals on one map; the rules play the other side
        seats["P" if seat == "H" else "H"] = "rules"
    m = Match(a.seed if a.seed is not None else 7, a.mode, seats, a.rouses, hooks=not a.bare, ghost=a.ghost,
              feedback=not a.no_feedback_line)
    srv._live[mid] = m
    srv._save(mid, m)
    print(json.dumps(m.status(None if a.rules else seat), indent=1))


def cmd_rematch(a):
    """The closing offer's door: a fresh match on the same course (seed, mode, seats, rules)."""
    srv, old = _open(a.old)
    try:
        m0 = srv._get(old)
    except KeyError as e:
        print(e.args[0], file=sys.stderr)
        return 1
    nsrv, mid = _open(a.new)
    if nsrv._path(mid).exists():
        print(f"{a.new} exists; pick a new file", file=sys.stderr)
        return 1
    from . import marks
    seed = marks.next_course(m0.seed) if a.new_course else m0.seed
    m = Match(seed, m0.mode, m0.seats, m0.rouses, rules=m0.world.rules, hooks=m0.hooks, ghost=m0.ghost,
              feedback=m0.feedback)
    if m.hooks:  # round 10: the close must see the seat's own earlier matches, not only the repo shelf
        tapes = marks.shelf_with(Path(a.old).parent)
        m.course = {s: marks.standing(marks.course_of(m.seats, s, seed, m.mode, m.world.rules), tapes,
                                      ghost=m.ghost)
                    for s, k in m.seats.items() if k == "mind"}
    nsrv._live[mid] = m
    nsrv._save(mid, m)
    seat = a.seat
    if seat is None:
        minds = [s for s, k in m.seats.items() if k == "mind"]
        seat = minds[0] if len(minds) == 1 else None
    print(json.dumps(m.status(seat), indent=1))


def cmd_report(a):
    srv, mid = _open(a.file)
    print(srv.report(mid, a.seat))


def cmd_reply(a):
    srv, mid = _open(a.file)
    text = sys.stdin.read() if a.reply == "-" else Path(a.reply).read_text()
    r = srv.orders(mid, a.seat, text)
    print(json.dumps(r, indent=1, ensure_ascii=False))
    if r["ok"] and srv._get(mid).done:
        _quietly(lambda: _cost_local(srv, mid))
    return 0 if r["ok"] else 1


def _quietly(fn):
    """Filing a cost must never break a game: say what went wrong on stderr and go on."""
    try:
        return fn()
    except Exception as e:
        print(f"cost not filed: {type(e).__name__}: {e}", file=sys.stderr)


def _minds(m):
    return [s for s, k in sorted(m.seats.items()) if k == "mind"]


def _cost_local(srv, mid):
    from . import cost
    m = srv._get(mid)
    return cost.file_local(srv._path(mid), _minds(m), m.rouse)


def cmd_cost(a):
    from . import cost
    p = Path(a.file)
    tape = json.loads(p.read_text())
    minds = [s for s, k in sorted((tape.get("seats") or {"P": "mind"}).items()) if k == "mind"]
    rouses = len(tape.get("summaries", []))
    side = cost.side_path(p)
    if a.transcript:
        rec = _cost_given(a)
        cost.save(side, p.stem, cost.load(side) | {rec["role"]: rec}, rouses)
    elif a.file_it:
        cost.file_local(p, minds, rouses)
    print("\n".join(cost.lines(cost.load(side), minds, rouses)))


def _cost_given(a):
    from . import cost
    if not a.role:
        raise SystemExit("sn5 cost: --transcript needs --role (P, H, referee, bettor-NAME, kibitzer-NAME)")
    try:
        rec = cost.measure_all(cost.read_lines(a.transcript), a.role)
    except (ValueError, OSError) as e:
        raise SystemExit(f"sn5 cost: {e}")
    if rec is None:
        raise SystemExit("sn5 cost: no API calls in that transcript")
    return rec


def _cost_bucket(w, mid, roles):
    """Measure these roles from the transcripts this session can read, and file what is found."""
    from . import bucket, cost
    ts = cost.read_lines(cost.session_transcripts())
    found = [r for role in roles if (r := cost.measure(ts, mid, role))]
    bucket.file_costs(w, mid, found)
    return found


def cmd_bucket_cost(a):
    from . import bucket, cost
    w = _wire()
    try:
        minds, rouse, _ = bucket.table(w, a.match)
        if a.transcript:
            bucket.file_costs(w, a.match, [_cost_given(a)])
        elif a.file_it:
            _cost_bucket(w, a.match, [a.role] if a.role else [*minds, "referee"])
        roles = bucket.costs(w, a.match)
    except (ValueError, bucket.Broken) as e:
        raise SystemExit(f"sn5 bucket cost: {e}")
    if a.out:
        side = cost.side_path(a.out)
        cost.save(side, Path(a.out).stem, cost.load(side) | roles, rouse)
    print("\n".join(cost.lines(roles, minds, rouse, referee=True)))


def cmd_rules(a):
    srv, mid = _open(a.file)
    m = srv._get(mid)
    r = srv.orders(mid, a.seat, rules_reply(m.world, a.seat))
    print(json.dumps(r, indent=1))
    if m.done:
        _quietly(lambda: _cost_local(srv, mid))


def cmd_status(a):
    srv, mid = _open(a.file)
    seat = a.seat
    if seat is None:  # a lone mind at the table sees its own side by default
        minds = [s for s, k in srv._get(mid).seats.items() if k == "mind"]
        seat = minds[0] if len(minds) == 1 else None
    print(json.dumps(srv.status(mid, seat), indent=1))


def verify(path):
    tape = json.loads(Path(path).read_text())
    m, problems = Match.replay(tape)
    return m, problems


def cmd_verify(a):
    bad = 0
    for f in a.tapes:
        m, problems = verify(f)
        mark = "✓" if not problems else "✗"
        bad += bool(problems)
        s = m.status() if m else {}
        print(f"{mark} {Path(f).name}: rouse {s.get('rouse')} h{s.get('hour', 0):.0f} "
              + (f"Ni {s['ni_banked_t']:.1f} t " if "ni_banked_t" in s else "")
              + (f"hive bank {s['hive_bank_t']:.1f} t " if "hive_bank_t" in s else "")
              + "; ".join(problems))
    return 1 if bad else 0


def cmd_stream(a):
    from .stream import stream
    tape = json.loads(Path(a.tape).read_text())
    for line in stream(tape, a.every):
        sys.stdout.write(json.dumps(line, separators=(",", ":")) + "\n")


def cmd_chatter(a):
    from .chatter import sheets
    from .chatter_voice import check, voice
    tape = json.loads(Path(a.tape).read_text())
    src = Path(a.tape).resolve()
    out = Path(a.out) if a.out else (src.parents[1] / "chatter" / src.name if src.parent.name == "tapes"
                                     else src.with_suffix(".chatter.json"))
    sh = sheets(tape, library=src.parent, name=src.stem)
    if sh["problems"]:
        print("tape did not verify: " + "; ".join(sh["problems"]), file=sys.stderr)
        return 1
    if a.sheets:
        print(json.dumps(sh, indent=1, ensure_ascii=False))
        return 0
    if a.check:
        problems = check(json.loads(out.read_text()), sh)
        print(f"{'✓' if not problems else '✗'} {out.name}" + "".join(f"\n  {x}" for x in problems))
        return 1 if problems else 0
    side = voice(sh, a.backend, budget=a.budget, log=lambda s: print(s, file=sys.stderr))
    if a.backend == "dry":
        print(json.dumps(side["usage"]))
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(side, indent=1, ensure_ascii=False) + "\n")
    u = side["usage"]
    print(f"{out}: {len(side['lines'])} lines, {u['calls']} calls, {u['total']} tokens"
          + (" (truncated at budget)" if side["truncated"] else ""))
    return 0


def cmd_records(a):
    from . import marks
    rows = marks.records()
    for k in sorted(rows, key=lambda k: (k[3].split("."), k[0], k[1], k[4])):
        r = rows[k]
        if a.rules and k[3] != a.rules:
            continue
        rec = f"record h{r['record']['h']:.0f} ({r['record']['tape']})" if r["record"] else "no record"
        pace = f"; pace h{r['pace']['h']:.0f} ({r['pace']['tape']})" if r["pace"] else ""
        print(f"{marks.course_words(r['course'])}: {rec}{pace}; {r['runs']} mind run(s)")


def cmd_marks(a):
    from . import marks
    bad = 0
    for f in a.tapes:
        got, problems = marks.marks(json.loads(Path(f).read_text()))
        bad += bool(problems)
        print(json.dumps({"tape": Path(f).stem, "problems": problems, "marks": got}, ensure_ascii=False))
    return 1 if bad else 0


def cmd_selftest(a):
    from . import selftest
    return selftest.run(Path(__file__).resolve().parents[2] / "tapes", tapes=not a.no_tapes)


def _who(text):
    office, _, sign = text.partition(":")
    if not office or not sign:
        raise SystemExit(f"expected OFFICE:SIGN, not {text!r}")
    return {"office": office, "sign": sign}


def _seal_from(a, cmd):
    from . import arbor
    seats = {}
    for spec in a.seat:
        seat, _, who = spec.partition("=")
        bind = "sign"
        # P=OFFICE:SIGN+office: any sign the office sends plays (so a sign-bound seat's
        # sign cannot itself end in "+office")
        if who.endswith("+office"):
            who, bind = who[:-len("+office")], "office"
        if who == "rules" and bind == "office":
            raise SystemExit(f"--seat {spec}: a rules seat has no office to bind")
        seats[seat] = {"kind": "rules"} if who == "rules" else (
            {"kind": "mind", **_who(who)} | ({"bind": "office"} if bind == "office" else {}))
    for spec in a.seat_deadline:
        seat, _, mins = spec.partition("=")
        if seat not in seats or not (mins.isascii() and mins.isdigit()):
            raise SystemExit(f"--seat-deadline {spec}: want SEAT=MINUTES for a seat given by --seat")
        seats[seat]["deadline_min"] = int(mins)
    try:
        seed = a.seed
        if seed is None:
            seed = 7 if cmd == "arbor" else secrets.randbits(32)
        return arbor.make_seal(seed, a.mode, a.rouses, seats, deadline_min=a.deadline_min,
                               **({"rules": a.rules} if getattr(a, "rules", None) else {}))
    except ValueError as e:
        raise SystemExit(f"sn5 {cmd} plant: {e}")


def cmd_arbor_plant(a):
    from . import arbor
    seal = _seal_from(a, "arbor")
    try:
        params = arbor.plant(seal, _who(a.referee), a.title)
    except ValueError as e:
        raise SystemExit(f"sn5 arbor plant: {e}")
    print(json.dumps(params, indent=1, ensure_ascii=False))


def _wire():
    from . import bucket
    try:
        return bucket.HfWire()
    except ImportError:
        raise SystemExit("sn5 bucket needs huggingface_hub: uv sync --extra bucket "
                         "(or uv run --with 'huggingface_hub>=1.15' sn5 bucket ...)")


def cmd_bucket_plant(a):
    from . import bucket
    seal = _seal_from(a, "bucket")
    try:
        mid = bucket.plant(_wire(), seal, _who(a.referee), title=a.title)
    except ValueError as e:
        raise SystemExit(f"sn5 bucket plant: {e}")
    print(mid)
    minds = [(s, v) for s, v in sorted(seal["seats"].items()) if v["kind"] == "mind"]
    print(f"\nplanted in {bucket.BUCKET}/{bucket.base(mid)}\n"
          f"referee: sn5 bucket referee {mid} --referee {a.referee}\n"
          + "".join(f"seat {s}: sn5 bucket read|wait {mid} --seat {s}; "
                    f"sn5 bucket reply {mid} orders.txt --seat {s} --from {v['sign']}\n" for s, v in minds),
          file=sys.stderr)


def cmd_bucket_tick(a):
    from . import bucket
    try:
        w = _wire()
        r = bucket.tick(w, a.match, _who(a.referee), start=a.start)
        print(json.dumps(r))
        if r["done"]:
            _quietly(lambda: _cost_bucket(w, a.match, ["referee"]))
    except (ValueError, bucket.Broken) as e:
        raise SystemExit(f"sn5 bucket tick: {e}")


def cmd_bucket_referee(a):
    """Attended loop: tick every --every seconds until the match ends (or --max-min passes)."""
    import time
    from . import bucket, cost
    w, ref, cache = _wire(), _who(a.referee), {}
    stop = time.time() + a.max_min * 60
    while True:
        try:
            r = bucket.tick(w, a.match, ref, start=a.start, cache=cache)
        except (ValueError, bucket.Broken) as e:
            raise SystemExit(f"sn5 bucket referee: {e}")
        except Exception as e:  # a network blip: say so and tick again next time
            print(f"tick failed, retrying: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            r = {"wrote": 0}
        if r["wrote"]:
            print(json.dumps(r), flush=True)
        if r.get("done"):
            _quietly(lambda: _cost_bucket(w, a.match, ["referee"]) or bucket.file_costs(
                w, a.match, [cost.program_referee()]))
            return
        if time.time() > stop:
            return
        time.sleep(a.every)


def _hand(w, a):
    from . import bucket
    try:
        return bucket.hand(w, a.match, a.seat, legend=getattr(a, "legend", False))
    except (FileNotFoundError, KeyError):
        raise SystemExit(f"sn5 bucket: no hand for seat {a.seat} in match {a.match} "
                         f"(is it a mind seat, and is the match id right?)")
    except ValueError as e:
        raise SystemExit(f"sn5 bucket: {e}")


def _show(w, a, text):
    """Print a hand. Once the match is over, also file what this seat cost, off its own transcript."""
    from . import bucket
    print(text, flush=True)
    if bucket.hand_key(text).startswith("over"):
        _quietly(lambda: _cost_bucket(w, a.match, [a.seat]))


def cmd_bucket_read(a):
    w = _wire()
    _show(w, a, _hand(w, a))


def cmd_bucket_wait(a):
    """Block until the hand moves past this seat's last reply: the next report, a refusal or
    the end. Returns at once if that has already happened."""
    import time
    from . import bucket
    w = _wire()
    first = _hand(w, a)
    sent = a.rouse if a.rouse is not None else bucket.last_rouse_sent(w, a.match, a.seat)
    stop = time.time() + a.max_min * 60
    h = first
    while True:
        if bucket.moved(h, sent, first):
            _show(w, a, h)
            return
        if time.time() > stop:
            raise SystemExit(f"sn5 bucket wait: the hand did not move in {a.max_min} min "
                             f"(still {bucket.hand_key(h)}); run wait again")
        time.sleep(a.every)
        h = _hand(w, a)


def cmd_bucket_reply(a):
    from . import bucket
    text = sys.stdin.read() if a.reply == "-" else Path(a.reply).read_text()
    try:
        w = _wire()
        _hand(w, a)  # refuses a seat letter with no hand in this match
        print(bucket.reply(w, a.match, a.seat, text, sign=a.sign))
        print("sent; the referee parses it when it lands. `sn5 bucket wait` shows accepted (ack), "
              "refused or dropped (with why) or your next report.")
    except ValueError as e:
        raise SystemExit(f"sn5 bucket reply: {e}")


def cmd_arbor_tick(a):
    """Read an XRANGE of net:arbor:<tree>:events (as JSON) and print what the referee owes."""
    from . import arbor
    log = json.loads(Path(a.log).read_text())
    ref = _who(a.referee)
    import time
    now = a.now_ms if a.now_ms is not None else int(time.time() * 1000)
    print(json.dumps(arbor.owed(log, ref, a.tree, now, start=a.start), indent=1, ensure_ascii=False))
    if a.tape:
        tb = arbor.fold(log, ref["sign"])
        if not tb.m.done:
            print(f"note: match not over (rouse {tb.m.rouse} of {tb.m.rouses}); the tape is partial",
                  file=sys.stderr)
        Path(a.tape).write_text(json.dumps(tb.tape(a.tree), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sn5", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("file")
    p.add_argument("--seed", type=int)
    p.add_argument("--mode", default="race", choices=["race", "sandbox"])
    p.add_argument("--rouses", type=int, default=20)
    p.add_argument("--rules", action="store_true", help="rules play the seat")
    p.add_argument("--hive", action="store_true", help="seat H, the hive, alone (rules 5.2)")
    p.add_argument("--vs-rules", action="store_true", help="add the other side, played by the rules")
    p.add_argument("--bare", action="store_true", help="no course line, no closing debrief (hooks off)")
    p.add_argument("--ghost", action="store_true", help="also a per-rouse word of the record run (hooks step 2)")
    p.add_argument("--no-feedback-line", action="store_true",
                   help="leave the {branch:F} playtester line out of the reply template")
    p.set_defaults(fn=cmd_new)
    for name, fn in (("report", cmd_report), ("status", cmd_status), ("rules", cmd_rules)):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--seat", default=None if name == "status" else "P",
                       help="status: one side's numbers; left out, the lone mind's side, else all")
        p.set_defaults(fn=fn)
    p = sub.add_parser("reply")
    p.add_argument("file")
    p.add_argument("reply")
    p.add_argument("--seat", default="P")
    p.set_defaults(fn=cmd_reply)
    p = sub.add_parser("verify")
    p.add_argument("tapes", nargs="+")
    p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("stream")
    p.add_argument("tape")
    p.add_argument("--every", type=float, default=600.0)
    p.set_defaults(fn=cmd_stream)
    p = sub.add_parser("arbor", help="play over a colony arbor tree")
    asub = p.add_subparsers(dest="arbor_cmd", required=True)
    q = asub.add_parser("plant")
    q.add_argument("--seed", type=int)
    q.add_argument("--mode", default="race", choices=["race", "sandbox"])
    q.add_argument("--rouses", type=int, default=20)
    q.add_argument("--seat", action="append", default=[], help="P=OFFICE:SIGN or H=rules")
    q.add_argument("--referee", required=True, help="OFFICE:SIGN")
    q.add_argument("--title")
    q.add_argument("--deadline-min", type=int, help="minutes a rouse stays open before the rules stand in")
    q.add_argument("--seat-deadline", action="append", default=[],
                   help="SEAT=MINUTES: this seat's own clock, over --deadline-min (a slow engine, a daily seat)")
    q.set_defaults(fn=cmd_arbor_plant)
    q = asub.add_parser("tick")
    q.add_argument("log", help="JSON list of [event id, fields] from the tree's event stream")
    q.add_argument("--tree", required=True)
    q.add_argument("--referee", required=True, help="OFFICE:SIGN")
    q.add_argument("--tape", help="also write the tape folded so far")
    q.add_argument("--now-ms", type=int, help="the clock, in ms (default: now)")
    q.add_argument("--start", action="store_true", help="start the deadline clock (posts TABLE table|0)")
    q.set_defaults(fn=cmd_arbor_tick)
    p = sub.add_parser("bucket", help="play over a shared HF bucket (docs/v5-bucket.md)")
    bsub = p.add_subparsers(dest="bucket_cmd", required=True)
    q = bsub.add_parser("plant")
    q.add_argument("--seed", type=int, help="default: a random seed")
    q.add_argument("--mode", default="race", choices=["race", "sandbox"])
    q.add_argument("--rouses", type=int, default=20)
    q.add_argument("--rules", help="pin a ruleset (default: the newest)")
    q.add_argument("--seat", action="append", default=[], help="P=OFFICE:SIGN or H=rules")
    q.add_argument("--referee", required=True, help="OFFICE:SIGN")
    q.add_argument("--title")
    q.add_argument("--deadline-min", type=int, help="minutes a rouse stays open before the rules stand in")
    q.add_argument("--seat-deadline", action="append", default=[], help="SEAT=MINUTES")
    q.set_defaults(fn=cmd_bucket_plant)
    for name, fn in (("tick", cmd_bucket_tick), ("referee", cmd_bucket_referee)):
        q = bsub.add_parser(name)
        q.add_argument("match")
        q.add_argument("--referee", required=True, help="OFFICE:SIGN")
        q.add_argument("--start", action="store_true", help="start the deadline clock")
        if name == "referee":
            q.add_argument("--every", type=float, default=15.0)
            q.add_argument("--max-min", type=float, default=120.0)
        q.set_defaults(fn=fn)
    for name, fn in (("read", cmd_bucket_read), ("wait", cmd_bucket_wait)):
        q = bsub.add_parser(name)
        q.add_argument("match")
        q.add_argument("--seat", required=True, help="P or H")
        if name == "read":
            q.add_argument("--legend", action="store_true", help="every legend line shown so far, not the report")
        if name == "wait":
            q.add_argument("--every", type=float, default=20.0)
            q.add_argument("--max-min", type=float, default=9.0)
            q.add_argument("--rouse", type=int, help="the rouse you last replied to (default: read from your last reply file)")
        q.set_defaults(fn=fn)
    q = bsub.add_parser("reply")
    q.add_argument("match")
    q.add_argument("reply", help="file with your orders, or - for stdin")
    q.add_argument("--seat", required=True, help="P or H")
    q.add_argument("--from", dest="sign", help="your sign (left out, the seat's path is your identity)")
    q.set_defaults(fn=cmd_bucket_reply)
    q = bsub.add_parser("cost", help="tokens by seat (docs/v5-cost.md)")
    q.add_argument("match")
    q.add_argument("-o", "--out", metavar="TAPE", help="also write the sidecar for this tape file")
    p = sub.add_parser("cost", help="tokens by seat of a local match or a tape")
    p.add_argument("file")
    for q, fn in ((q, cmd_bucket_cost), (p, cmd_cost)):
        q.add_argument("--file", dest="file_it", action="store_true",
                       help="measure from this session's transcripts (its own and its subagents') and file it first")
        q.add_argument("--transcript", action="append", default=[],
                       help="count these whole transcripts for --role instead of searching")
        q.add_argument("--role", help="P, H, referee, bettor-NAME or kibitzer-NAME")
        q.set_defaults(fn=fn)
    p = sub.add_parser("chatter")
    p.add_argument("tape")
    p.add_argument("-o", "--out")
    p.add_argument("--backend", default="cli", choices=["cli", "api", "dry"])
    p.add_argument("--budget", type=int, default=100_000)
    p.add_argument("--check", action="store_true", help="check the existing sidecar instead")
    p.add_argument("--sheets", action="store_true", help="print the sheets the voice would get")
    p.set_defaults(fn=cmd_chatter)
    p = sub.add_parser("rematch")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--seat", default=None)
    p.add_argument("--new-course", action="store_true", help="the next seed on the course ring, same seats and rules")
    p.set_defaults(fn=cmd_rematch)
    p = sub.add_parser("records")
    p.add_argument("--rules")
    p.set_defaults(fn=cmd_records)
    p = sub.add_parser("marks")
    p.add_argument("tapes", nargs="+")
    p.set_defaults(fn=cmd_marks)
    p = sub.add_parser("selftest")
    p.add_argument("--no-tapes", action="store_true",
                   help="skip the tape replays (CI: pytest's test_tapes already replays every tape)")
    p.set_defaults(fn=cmd_selftest)
    a = ap.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
