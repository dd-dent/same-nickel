"""The newcomer watch page's story cut (v5/watch/build_story.py).

{state:intensity|guarding[0.7]|}
Read-only over bundled streams: it must reproduce the committed data exactly, use only
glossary words it defines, and narrate any event without crashing.
"""

import importlib.util
import json
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

WATCH = Path(__file__).resolve().parents[1] / "watch"
_spec = importlib.util.spec_from_file_location("build_story", WATCH / "build_story.py")
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)


def test_committed_data_is_what_the_cut_makes(tmp_path):
    bs.main([], out=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(p.name for p in (WATCH / "data").iterdir()), \
        "watch/data/ holds files the cut no longer makes"
    for p in sorted(tmp_path.iterdir()):
        assert p.read_bytes() == (WATCH / "data" / p.name).read_bytes(), f"{p.name} is stale: rerun watch/build_story.py"


def test_every_story_is_sound(tmp_path):
    bs.main([], out=tmp_path)
    for s in bs.STORIES:
        d = json.loads((tmp_path / f"{s['tape']}.json").read_text())
        ts = [e["t"] for e in d["ticker"]]
        assert ts == sorted(ts)
        assert all(0 <= t <= d["dur"] for t in ts)
        assert [f[0] for f in d["frames"]] == sorted(f[0] for f in d["frames"])
        assert d["end"]["verified"]
        # the bars end where the stream's own end line does
        last = d["frames"][-1]
        assert abs(last[1] - d["end"]["P"]) < 0.06 and abs(last[2] - d["end"]["H"]) < 0.06
        days = [e["day"] for e in d["ticker"] if e["side"] == "day"]
        assert days == [x["n"] for x in d["days"]] == list(range(len(days)))
        for e in d["ticker"]:
            assert set(bs.glossary_keys(e["text"])) <= set(bs.GLOSSARY)
            assert e["text"].count("[[") == e["text"].count("]]")


def test_slugs_are_plain_hash_names():
    import re
    slugs = [s["slug"] for s in bs.STORIES]
    assert len(set(slugs)) == len(slugs)
    assert all(re.fullmatch(r"[a-z0-9-]+", s) for s in slugs)


@given(st.text(alphabet=st.sampled_from("ab[]|"), max_size=30))
def test_glossary_keys_never_crash(text):
    for k in bs.glossary_keys(text):
        assert "]]" not in k


@given(st.floats(min_value=0, max_value=1e7, allow_nan=False))
def test_tonnes_read_as_numbers(x):
    s = bs.t1(x)
    assert s.endswith((" t", " kg")) and "nan" not in s and "-" not in s


_KINDS = sorted(bs.QUIET | {
    "dusk", "dawn", "depart", "arrive", "chunk_cut", "chunk_delivered", "lifted", "nickel_harvested", "assembled",
    "cohort_launch", "cohort_arrive", "bored", "stowed", "out_of_reach", "rock_spent", "haul_next", "grievance",
    "slowdown", "back_to_work", "refusal", "refusal_over", "stood_down", "short_load", "wages", "tanks_dry", "froze",
    "lost", "target_reached", "hive_target", "something_new"})
_IDS = st.sampled_from(["RING", "NEST", "Q-1", "M-01", "D1", "F1", "K3"])
_NUM = st.floats(min_value=0, max_value=5000, allow_nan=False)
_EVENT = st.fixed_dictionaries({"kind": st.sampled_from(_KINDS), "t": st.floats(min_value=0, max_value=1e6)}, optional={
    "ship": _IDS, "frm": _IDS, "to": _IDS, "at": _IDS, "rock": _IDS, "site": _IDS, "spent": _IDS, "furnace": _IDS,
    "cohort": _IDS, "loop": _IDS, "column": _IDS, "item": st.sampled_from(["drone", "furnace", "column", "coupled",
                                                                            "refinery", "scoop", "widget"]),
    "why": st.sampled_from(["forage", "carry", "guard", "long shift", "stripped rock", "odd"]),
    "cargo_t": _NUM, "t_": _NUM, "ni_t": _NUM, "slag_t": _NUM, "workers_t": _NUM, "soldiers_t": _NUM,
    "hours": _NUM, "need_kms": _NUM, "have_kms": _NUM, "morale": st.integers(0, 1000), "carry_t": _NUM,
    "ordered_t": _NUM, "ni_kg": _NUM, "bank_t": _NUM, "mirror_km": _NUM, "cause": st.text(alphabet="abc xyz", max_size=10)})


def _complete(e):
    # every field a kind reads, so a missing one is the stream's problem, not this test's
    for key in ("ship", "frm", "to", "at", "rock", "site", "spent", "furnace", "loop"):
        e.setdefault(key, "M-01")
    for key in ("t_", "ni_t", "workers_t", "hours", "need_kms", "have_kms", "carry_t", "ordered_t", "ni_kg", "bank_t"):
        e.setdefault(key, 1.0)
    e.setdefault("morale", 500)
    e.setdefault("why", "forage")
    return e


@given(st.lists(_EVENT, max_size=12))
def test_narrator_says_any_event_in_plain_words(events):
    system = {"rocks": [{"id": "Q-1", "odd": "ataxite"}, {"id": "M-01"}]}
    nar = bs.Narrator(system)
    for e in events:
        said = nar.say(_complete(dict(e)))
        if said:
            side, text, big = said
            assert side in ("P", "H") and isinstance(big, bool) and text
            assert set(bs.glossary_keys(text)) <= set(bs.GLOSSARY)
            assert "{" not in text and "None" not in text


def test_hive_score_prefers_kept_then_bank():
    assert bs.score({"stock_g": {"ni": 2_500_000}, "hive": {"bank_g": 1_000_000}}) == (2.5, 1.0)
    assert bs.score({"stock_g": {"ni": 0}, "hive": {"bank_g": 1_000_000, "kept_g": 3_000_000}}) == (0.0, 3.0)
    assert bs.score({}) == (0.0, 0.0)
