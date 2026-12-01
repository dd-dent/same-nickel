"""Cut the console's data: one spectator stream per tape, plus the tape.

    cd v5 && uv run python console/build_data.py

Writes console/data/<tape id>.jsonl (exactly what `sn5 stream` prints) and
console/data/<tape id>.json (the tape, for the seat's replies), and
console/data/index.json listing them. The console reads only these files.
"""

import json
import pathlib

from sn5.stream import stream

HERE = pathlib.Path(__file__).resolve().parent
TAPES = HERE.parent / "tapes"
OUT = HERE / "data"


def main():
    OUT.mkdir(exist_ok=True)
    index = []
    for path in sorted(TAPES.glob("*.json")):
        tape = json.loads(path.read_text())
        lines = stream(tape)
        (OUT / f"{path.stem}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines))
        (OUT / path.name).write_text(path.read_text())
        end = lines[-1]
        index.append({"id": path.stem, "seed": tape["seed"], "mode": tape["mode"],
                      "seats": tape["seats"], "verified": end["verified"]})
        print(path.stem, len(lines), "lines, verified" if end["verified"] else end["problems"])
    (OUT / "index.json").write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    main()
