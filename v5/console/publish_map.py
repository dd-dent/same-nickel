"""Print what to publish for one shelf of the works console, in parts.

    uv run python console/publish_map.py recent --since 8494390 --page /some/scratch/dir > /tmp/parts.json

A version holds 256 MB and one publish carries at most 64 MB and 256 files (or 256 removals), so the data goes up in
parts of at most 55 MB, with data/index.json and data/shelf.json in the last part (a page that loads
mid-way still finds only streams it has). Each part is {"files": [{"as", "path"}], "remove": [...]},
the arguments of publish_files.

--since REV  only files that changed since REV or whose match wasn't on this shelf then (the rest is live already)
--page DIR   also the page and its scripts, in the last part; index.html is written to DIR with the
             shelf's own title and the document shell that publish_files does not add
--drop SHELF remove the files of the matches that are on SHELF now, after the last files (after moving a cut
             forward). First publish SHELF and open them there
"""

import argparse
import json
import pathlib
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"
PART = 55_000_000
FILES = 200
REMOVALS = 250
SCRIPTS = ("fight.js", "hoard.js", "fog.js", "splat.js")
TITLE = "<title>Same Nickel works console</title>"
SHELL = ('<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,'
         'viewport-fit=cover"><style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);'
         'padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;'
         'padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}img{max-width:100%}'
         '[hidden]:not([hidden=until-found i]){display:none!important}</style></head><body>\n')


def tape_files(ids, strict=True):
    out = []
    for i in ids:
        for tail in (".jsonl.gz.b64", ".json"):  # every tape has these two; a stale index must not publish without them
            if strict and not (DATA / f"{i}{tail}").exists():
                raise SystemExit(f"{i}{tail} is in the index but not in console/data: rerun build_data.py")
            out.append(f"{i}{tail}")
        if (DATA / f"{i}.chatter.json").exists():
            out.append(f"{i}.chatter.json")
    return out


def page(shelf, into):
    """The page for one shelf, written to `into`: the repo's index.html with that shelf's title, in a document."""
    text = (HERE / "index.html").read_text()
    if text.count(TITLE) != 1:
        raise SystemExit("index.html has no single title to replace")
    into.mkdir(parents=True, exist_ok=True)
    out = into.resolve() / "index.html"
    out.write_text(SHELL + text.replace(TITLE, f"<title>{shelf['title']}</title>") + "\n</body></html>")
    return out


def parts(here, shelves, since=None, drop=None, into=None):
    def ids(k):
        return [x["id"] for x in json.loads((DATA / shelves[k]["index"]).read_text())]

    names = tape_files(ids(here))
    if since:
        changed = subprocess.run(["git", "diff", "--name-only", since, "HEAD", "--", str(DATA)],
                                 cwd=HERE, capture_output=True, text=True, check=True).stdout.split()
        changed = {pathlib.Path(p).name for p in changed}
        then = subprocess.run(["git", "show", f"{since}:./data/{shelves[here]['index']}"], cwd=HERE, capture_output=True, text=True)
        had = set(tape_files([x["id"] for x in json.loads(then.stdout)], strict=False)) if then.returncode == 0 else set()
        names = [n for n in names if n in changed or n not in had]
    out, cur, size = [], [], 0
    for n in names:
        b = (DATA / n).stat().st_size
        if cur and (size + b > PART or len(cur) >= FILES):
            out.append({"files": cur, "remove": []})
            cur, size = [], 0
        cur.append({"as": f"data/{n}", "path": str(DATA / n)})
        size += b
    if into:
        cur.append({"as": "index.html", "path": str(page(shelves[here], into))})
        cur += [{"as": n, "path": str((HERE / n).resolve())} for n in SCRIPTS]
    cur += [{"as": "data/index.json", "path": str(DATA / shelves[here]["index"])},
            {"as": "data/shelf.json", "path": str(DATA / shelves[here]["card"])}]
    out.append({"files": cur, "remove": []})
    gone = [f"data/{n}" for n in tape_files(ids(drop))] if drop else []
    return out + [{"files": [], "remove": gone[i:i + REMOVALS]} for i in range(0, len(gone), REMOVALS)]


def main():
    from build_data import SHELVES  # needs sn5 on the path: run with uv
    ap = argparse.ArgumentParser()
    ap.add_argument("shelf", choices=tuple(SHELVES))
    ap.add_argument("--since")
    ap.add_argument("--drop", choices=tuple(SHELVES))
    ap.add_argument("--page", type=pathlib.Path)
    a = ap.parse_args()
    if a.drop == a.shelf:
        ap.error("--drop names the other shelf, the one the matches moved to")
    print(json.dumps(parts(a.shelf, SHELVES, a.since, a.drop, a.page), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
