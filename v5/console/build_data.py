"""Cut the console's data: one spectator stream per tape, plus the tape.

    cd v5 && uv run python console/build_data.py [tape stem ...]

Writes console/data/<tape id>.jsonl.gz.b64 (exactly what `sn5 stream` prints, gzipped
with no timestamp so a rebuild is byte-identical, then base64, because the artifact
host serves text but not application/gzip; the page decodes and unzips it) and
console/data/<tape id>.json (the tape, for the seat's replies), and
console/data/index.json listing the newest shelf (middle.json and archive.json the older ones, see SHELVES
below). A tape with crew chatter (chatter/<tape id>.json,
see docs/v5-chatter.md) also gets console/data/<tape id>.chatter.json. The console
reads only these files.
"""

import base64
import gzip
import json
import pathlib
import re
from concurrent.futures import ProcessPoolExecutor

from sn5.marks import marks
from sn5.stream import stream

HERE = pathlib.Path(__file__).resolve().parent
TAPES = HERE.parent / "tapes"
CHATTER = HERE.parent / "chatter"
OUT = HERE / "data"
# a match longer than LONG_ROUSES is cut with 30 min frames instead of 10, and one
# longer than LONGER_ROUSES (a full 20-day sandbox) with hour frames, so the bundle
# stays under one 64 MB publish
LONG_ROUSES = 10
LONGER_ROUSES = 16
# The page holds 256 MB a version, so the console is several artifacts on the same index.html, newest first.
# Each tape is on one shelf: the first whose `tape` (numbered tapes) or `round` (long tapes, tapes/long/r<N>-...)
# it reaches. Each artifact reads data/index.json and data/shelf.json; a shelf's own are published from
# `index` and `card` under those names (console/publish_map.py). When the newest one nears the cap, move its
# `tape` and `round` up, or put a new row under it, and take nothing off an artifact before its new home is checked.
SHELVES = {
    "recent": {"tape": 460, "round": 22, "index": "index.json", "card": "shelf.json",
               "title": "Same Nickel works console", "label": "Newest matches",
               "url": "https://claude.ai/artifact/3PR5FsF3oNJfamxuzWF9rU"},
    "middle": {"tape": 146, "round": 13, "index": "middle.json", "card": "shelf-middle.json",
               "title": "Same Nickel works console: rounds 13 to 21", "label": "Rounds 13 to 21",
               "url": "https://claude.ai/artifact/SCeMcQTknpv5re6CKUXDxE"},
    "archive": {"tape": 0, "round": 0, "index": "archive.json", "card": "shelf-archive.json",
                "title": "Same Nickel works console: archive", "label": "Rounds 1 to 12",
                "url": "https://claude.ai/artifact/5du3AEzWiCGH5r2Cctyiju"},
}
POACH_ROUND = 15  # the long tapes named poach-... carry no round: they are round 15's
# the last word of a tape's name says who sat in the seat (P, or H for a hive tape)
SEAT_LABEL = {"rules": "the rule seat", "claude": "a mind", "opus": "an Opus mind",
              "sonnet": "a Sonnet mind", "haiku": "a Haiku mind", "fable": "a Fable mind",
              **{f"5.{n}": "the rule seat" for n in range(1, 100)}}  # a rules tape ends in its version
# round 10 on, a tape's name reads <n>-r10-seed<s>-<mode>-<side>-<tier>-<arm>-m<k>: which side the mind
# sat, its tier, the brief it was given, and which match of the seat's run it was (m2 = a rematch it called)
ARM = {"control": "the open brief", "rival": "a rival's record to beat",
       "sandbox1": "sandbox, no target", "sandbox2": "sandbox, no target",
       "sand1": "sandbox, no target", "sand2": "sandbox, no target",
       "sandbox": "sandbox, no target", "control1": "the open brief", "control2": "the open brief",
       "hive1": "the open brief, from the hive's side", "hive2": "the open brief, from the hive's side"}  # round 11's race1/race2 are two briefs of one race


def seat_words(stem):
    """Round 10's names: per-seat labels, the arm and the match, or {} for older names."""
    c = re.match(r"\d+-choffspace-(probe|hive)-", stem)
    if c:  # a seat from the CHOFF SPACE project, played on its own shelf and handed over
        return {"seat_labels": {"P" if c.group(1) == "probe" else "H": "a CHOFF SPACE mind"}}
    a = re.match(r"\d+-arbor-match(\d+)-.*-race-(\w+)-vs-(\w+)$", stem)
    if a:  # an arbor match: two named seats played over arbor branches, refereed by hand
        return {"seat_labels": {"P": f"{a.group(2).upper()}, an arbor seat", "H": f"{a.group(3).upper()}, an arbor seat"},
                "arm": f"arbor match {a.group(1)}"}
    g = re.match(r"\d+-r\d+-lineage-.*-race-(probe|hive)-(\w+)-(P\d+|H\d+)-(run\d+|gen\d+|ctl)$", stem)
    if g:  # round 16 on: a lineage's runs on fresh seeds; run 2 / gen 2 on holds the notes before it
        side, step = ("P" if g.group(1) == "probe" else "H"), g.group(4)
        n = int(step[3:]) if step != "ctl" else 0
        how = ("no note" if step == "ctl" else "no note" if n == 1
               else "holds the last run's note" if step.startswith("run") else f"holds the lineage note, rewritten by {n - 1} seats")
        return {"seat_labels": {side: SEAT_LABEL.get(g.group(2), "a mind")},
                "arm": f"lineage {g.group(3)}, " + ("control" if step == "ctl" else f"{step[:3]} {n}") + f": {how}"}
    k = re.match(r"\d+-bucket-m(\d+)-race-probe-(\w+)-vs-hive-(\w+)$", stem)
    if k:  # a match played over the colony-mail bucket: each seat's mind took its rouses from the bucket
        return {"seat_labels": {"P": SEAT_LABEL.get(k.group(2), "a mind"), "H": SEAT_LABEL.get(k.group(3), "a mind")},
                "arm": f"bucket match {k.group(1)}"}
    v = re.match(r"\d+-(league|r\d+)-seed\d+-race-(\w+)-v-(\w+)$", stem)
    if v:  # the holiday league and rounds 22 on: two minds a match, the probe named first
        return {"seat_labels": {"P": SEAT_LABEL.get(v.group(2), "a mind"), "H": SEAT_LABEL.get(v.group(3), "a mind")},
                "arm": "holiday league" if v.group(1) == "league" else f"round {v.group(1)[1:]}"}
    n = re.match(r"\d+-bucket-[a-z]+(?:-seed\d+)?-race-probe-([\w-]+)-vs-hive-([\w-]+)$", stem)
    if n:  # a bucket match between two named seats of the colony
        return {"seat_labels": {"P": f"{n.group(1).upper()}, a colony seat", "H": f"{n.group(2).upper()}, a colony seat"},
                "arm": "a bucket match"}
    r = re.match(r"\d+-r\d+-seed\d+-race-(probe|hive)-(\w+)-r(5)(\d+)$", stem)
    if r:  # round 18 on: one seat per ruleset, the name's last word says which rules it played
        return {"seat_labels": {"P" if r.group(1) == "probe" else "H": SEAT_LABEL.get(r.group(2), "a mind")},
                "arm": f"plays rules {r.group(3)}.{r.group(4)}"}
    f = re.match(r"\d+-cf-seed\d+-race-(probe|hive)-(\w+)-(P\d+|H\d+|r\d+-\d+)-.*-rules-(5\.\d+)$", stem)
    if f:  # a counterfactual: a mind's recorded replies replayed on later rules, a pace reference
        whose = f"tape {f.group(3).split('-')[1]}" if f.group(3).startswith("r") else f.group(3)  # r18-407: tape 407
        return {"seat_labels": {"P" if f.group(1) == "probe" else "H": f"{whose}'s {f.group(2).title()} replies, replayed"},
                "arm": f"counterfactual on rules {f.group(4)}"}
    m = re.search(r"-(?:race|sandbox)-(.+)-m(\d+)$", stem)
    if not m:
        return {}
    words, k = m.group(1).split("-"), int(m.group(2))
    if words[0] == "probe" or words[0] == "hive":
        side, tier, arm = ("P" if words[0] == "probe" else "H"), words[1], [w for w in words[2:] if w != "hive"]
        labels = {side: SEAT_LABEL.get(tier, "a mind")}
    else:  # "crew7fable-vs-opus-hive": seven Fables crew the probe, one Opus is the hive
        if len(words) < 3 or words[1] != "vs":
            return {"match": k}
        crew = re.fullmatch(r"crew(\d+)(\w+?)", words[0])
        labels = {"P": f"a crew of {crew.group(1)} {crew.group(2).title()} minds" if crew else "a crew of minds",
                  "H": SEAT_LABEL.get(words[2], "a mind")}
        arm = [w for w in words[3:] if w != "hive"]
    out = {"seat_labels": labels, "match": k}
    if arm and arm[0] in ARM:
        out["arm"] = ARM[arm[0]]
    return out


def tape_order(path):
    """The long sandbox shelf, then numbered tapes in number order (100 after 99); the picker lists newest first."""
    n = re.match(r"(\d+)-", path.name)
    return (1, int(n.group(1)), "") if n else (0, 0, path.name)



def shelf(path):
    """Which artifact carries this tape: a key of SHELVES."""
    n, r = re.match(r"(\d+)-", path.name), re.match(r"r(\d+)-", path.name)
    by, k = ("tape", int(n.group(1))) if n else ("round", int(r.group(1)) if r else POACH_ROUND if path.name.startswith("poach-") else float("inf"))
    return next(here for here, s in SHELVES.items() if k >= s[by])


def shelf_card(here):
    """data/shelf.json for one artifact: what it is and where the other shelves live."""
    return {"here": here, "title": SHELVES[here]["title"],
            "others": [{"url": s["url"], "label": f"{s['label']} ↗"} for k, s in SHELVES.items() if k != here]}


def cut(path):
    """Write one tape's files; return its index entry."""
    tape = json.loads(path.read_text())
    # long matches get coarser frames, or the bundle outgrows a page (plans and events are kept whole)
    n = len(tape.get("summaries", ()))
    lines = stream(tape, 3600.0 if n > LONGER_ROUSES else 1800.0 if n > LONG_ROUSES else 600.0,
                   plan_s=360.0 if n > LONGER_ROUSES else 120.0)  # and sparser plan paths, for the 256 MB page cap
    text = "".join(json.dumps(x) + "\n" for x in lines).encode()
    packed = base64.encodebytes(gzip.compress(text, 9, mtime=0))  # 76-column lines
    (OUT / f"{path.stem}.jsonl.gz.b64").write_bytes(packed)
    for old in (".jsonl", ".jsonl.gz"):  # earlier forms of the same stream
        (OUT / f"{path.stem}{old}").unlink(missing_ok=True)
    (OUT / path.name).write_text(path.read_text())
    end = lines[-1]
    talk = CHATTER / path.name
    if talk.exists():
        (OUT / f"{path.stem}.chatter.json").write_text(talk.read_text())
    print(path.stem, len(lines), "lines, verified" if end["verified"] else end["problems"])
    # round 7 on: "-offer" tapes ran with the closing offer and marks (header hooks), "-bare" without
    stem, offer = path.stem, None
    ghost = None  # round 8: "-ghost" tapes showed the record's banked curve each rouse, "-plain" not
    for tail, flag in (("-oddity", None), ("-offer", True), ("-bare", False), ("-ghost", None), ("-plain", None), ("-oddity", None)):
        if stem.endswith(tail):
            stem = stem[: -len(tail)]
            if tail == "-oddity":  # round 9: names the map (5.11's Q-1), not a condition
                continue
            if tail in ("-offer", "-bare"):
                offer = flag
            else:
                ghost = tail == "-ghost"
    extra = {}
    if offer is not None or tape.get("hooks"):
        extra["offer"] = bool(tape.get("hooks"))
    if ghost is not None or "ghost" in tape:
        extra["ghost"] = bool(tape.get("ghost"))
    if tape.get("hooks"):  # what each seat earned, for the spectator once the whistle goes
        got, _ = marks(tape)
        extra["marks"] = {seat: {"marks_v": m["marks_v"], "earned": m["earned"]} for seat, m in got.items()}
    return {"id": path.stem, "seed": tape["seed"], "mode": tape["mode"],
            "seats": tape["seats"], "verified": end["verified"],
            "seat_label": SEAT_LABEL.get(stem.rsplit("-", 1)[-1]), "gz": True, **extra,
            **seat_words(path.stem), **({"chatter": True} if talk.exists() else {})}


def main(only=()):
    """Cut every tape, or with names (tape stems) only those: the rest keep their index entries."""
    OUT.mkdir(exist_ok=True)
    index = {here: [] for here in SHELVES}
    known = {}
    if only:
        for name in (s["index"] for s in SHELVES.values()):
            if (OUT / name).exists():
                known.update({x["id"]: x for x in json.loads((OUT / name).read_text())})
    paths = sorted([*TAPES.glob("*.json"), *TAPES.glob("long/*.json")], key=tape_order)
    todo = [p for p in paths if not only or p.stem in only or p.stem not in known]
    with ProcessPoolExecutor() as pool:  # a tape is a replay of its own, so they cut side by side
        known.update({x["id"]: x for x in pool.map(cut, todo)})
    for path in paths:
        index[shelf(path)].append(known[path.stem])
    for here, s in SHELVES.items():
        (OUT / s["index"]).write_text(json.dumps(index[here], indent=1) + "\n")
        (OUT / s["card"]).write_text(json.dumps(shelf_card(here), indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    import sys

    main(set(sys.argv[1:]))
