"""Cut the console's data: one spectator stream per tape, plus the tape.

    cd v5 && uv run python console/build_data.py

Writes console/data/<tape id>.jsonl.gz.b64 (exactly what `sn5 stream` prints, gzipped
with no timestamp so a rebuild is byte-identical, then base64, because the artifact
host serves text but not application/gzip; the page decodes and unzips it) and
console/data/<tape id>.json (the tape, for the seat's replies), and
console/data/index.json listing them. A tape with crew chatter (chatter/<tape id>.json,
see docs/v5-chatter.md) also gets console/data/<tape id>.chatter.json. The console
reads only these files.
"""

import base64
import gzip
import json
import pathlib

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
# the last word of a tape's name says who sat in the seat (P, or H for a hive tape)
SEAT_LABEL = {"rules": "the rule seat", "claude": "a mind", "opus": "an Opus mind",
              "sonnet": "a Sonnet mind", "haiku": "a Haiku mind", "5.1": "the rule seat", "5.2": "the rule seat",
              "5.3": "the rule seat", "5.4": "the rule seat",
              "5.5": "the rule seat", "5.6": "the rule seat", "5.7": "the rule seat",
              "5.8": "the rule seat", "5.9": "the rule seat", "5.10": "the rule seat", "5.11": "the rule seat"}


def main():
    OUT.mkdir(exist_ok=True)
    index = []
    for path in sorted(TAPES.glob("*.json")):
        tape = json.loads(path.read_text())
        # long matches get coarser frames, or the bundle outgrows a page (plans and events are kept whole)
        n = len(tape.get("summaries", ()))
        lines = stream(tape, 3600.0 if n > LONGER_ROUSES else 1800.0 if n > LONG_ROUSES else 600.0)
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
            extra["marks"] = {seat: {"marks": m["marks"], "earned": m["earned"]} for seat, m in got.items()}
        index.append({"id": path.stem, "seed": tape["seed"], "mode": tape["mode"],
                      "seats": tape["seats"], "verified": end["verified"],
                      "seat_label": SEAT_LABEL.get(stem.rsplit("-", 1)[-1]), "gz": True, **extra,
                      **({"chatter": True} if talk.exists() else {})})
    (OUT / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    main()
