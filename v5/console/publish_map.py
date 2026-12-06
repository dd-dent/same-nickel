"""Print the Artifact publish maps for one shelf of the works console.

    python3 console/publish_map.py recent --since 8494390 --drop > /tmp/maps.json

The page holds 256 MB a version and one publish carries at most 64 MB, so the
data goes up in parts of at most 55 MB, with data/index.json and data/shelf.json
in the last part (a page that loads mid-way still finds only streams it has).
Paths are relative to the repository root (publish with root = the repo).

--since REV  only files changed since REV (what the live version already has is kept)
--drop       also null the other shelf's tape files (after moving the cut forward)
"""

import argparse
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"
REPO = HERE.parent.parent
PART = 55_000_000
# the archive artifact serves its own index and card under the names the page reads
SERVED = {"archive": {"archive.json": "index.json", "shelf-archive.json": "shelf.json"},
          "recent": {"index.json": "index.json", "shelf.json": "shelf.json"}}


def tape_files(ids):
    out = []
    for i in ids:
        for tail in (".jsonl.gz.b64", ".json"):  # every tape has these two; a stale index must not publish without them
            if not (DATA / f"{i}{tail}").exists():
                raise SystemExit(f"{i}{tail} is in the index but not in console/data: rerun build_data.py")
            out.append(f"{i}{tail}")
        if (DATA / f"{i}.chatter.json").exists():
            out.append(f"{i}.chatter.json")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shelf", choices=("recent", "archive"))
    ap.add_argument("--since")
    ap.add_argument("--drop", action="store_true")
    a = ap.parse_args()
    other = "archive" if a.shelf == "recent" else "recent"
    ids = lambda here: [x["id"] for x in json.loads((DATA / next(k for k, v in SERVED[here].items() if v == "index.json")).read_text())]
    names = tape_files(ids(a.shelf))
    if a.since:
        changed = subprocess.run(["git", "diff", "--name-only", a.since, "HEAD", "--", str(DATA)],
                                 cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
        changed = {pathlib.Path(p).name for p in changed}
        names = [n for n in names if n in changed]
    parts, cur, size = [], {}, 0
    for n in names:
        b = (DATA / n).stat().st_size
        if cur and size + b > PART:
            parts.append(cur)
            cur, size = {}, 0
        src = str((DATA / n).relative_to(REPO))
        cur[f"data/{n}"] = {"from": src, "contentType": "text/plain"} if n.endswith(".b64") else src
        size += b
    if a.drop:
        for n in tape_files(ids(other)):
            cur[f"data/{n}"] = None
    for src, served in SERVED[a.shelf].items():
        cur[f"data/{served}"] = str((DATA / src).relative_to(REPO))
    parts.append(cur)
    print(json.dumps(parts, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
