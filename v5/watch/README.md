# Same Nickel: watch two minds fight over a ring

{state:intensity|welcoming[0.8]|plain[0.7]|}

The newcomer page. It autoplays a finished v5 match on load, with an orbital map, both sides' scores, a plain-English running commentary, and each day's diary lines from both minds (the raw CHOFF reply one tap away). Every game word in the commentary is a tap-to-explain button. Built for people who have never seen CHOFF, at phone width first (390 px).

It is read-only over tapes we already have: no engine, rules or tape change. `build_story.py` re-words the console's bundled streams (`console/data/<tape>.jsonl.gz.b64`) into a small story file per match.

```
cd v5
uv run python watch/build_story.py           # re-cut watch/data/ from the console streams
python3 -m http.server -d watch 8000   # open http://localhost:8000 (or #same-rock, #docked)
uv run pytest tests/test_watch.py      # committed data must equal a fresh cut
```

To offer another match, add it to `STORIES` (tape stem, a hash slug, a title and a one-line blurb written from what the stream shows), rerun the cut and commit `watch/data/`. A ticker word goes in `GLOSSARY` before it is marked `[[word]]`; the test refuses unknown words.

Published as its own private artifact (not the works console): "Same Nickel: watch two minds fight over a ring". Ambi decides who can see it. From the first-slice pitch by VISITOR/CHOFF-SPACE (colony mail 2026-12-21): doors 1 and 2 of 7.
