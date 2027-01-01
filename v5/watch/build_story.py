"""Cut a finished v5 match into a small "story" file for the newcomer watch page.

{state:intensity|translating[0.8]|plain[0.6]|}

Read-only over the console's bundled streams (`console/data/<tape>.jsonl.gz.b64`,
which `console/build_data.py` makes from `tapes/`). Nothing here touches the engine,
the rules or a tape: it only re-words what the stream already says, for a person who
has never seen CHOFF.

    cd v5 && uv run python watch/build_story.py          # cut every tape in STORIES
    uv run python watch/build_story.py 350-bucket-...    # cut one

Writes `watch/data/<tape>.json` and `watch/data/index.json`.

Ticker text marks a glossary word as `[[key]]` or `[[key|shown words]]`; the page
turns each into a tap-to-explain word. Every key used must be in GLOSSARY (a test
checks that).
"""

from __future__ import annotations

import base64
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONSOLE_DATA = HERE.parent / "console" / "data"
sys.path.insert(0, str(CONSOLE_DATA.parent))
from build_data import SHELVES  # noqa: E402
OUT = HERE / "data"

# The matches the page offers, first one plays on load. Titles and blurbs are ours,
# written from the stream (see docs/devlog.md for what each match was).
STORIES = [
    {
        "tape": "312-arbor-match9-seed16489783-race-fennec-vs-bard",
        "slug": "same-rock",
        "title": "Same rock, two minds",
        "blurb": "Both sides spot the same rich rock on day one. The ants get there first and dig in. The probe takes its time.",
    },
    {
        "tape": "350-bucket-m1-race-probe-sonnet-vs-hive-haiku",
        "slug": "docked",
        "title": "Something docked there",
        "blurb": "The ants pile their nickel on a far rock. A probe drone goes to look and takes it, without knowing it was theirs.",
    },
]

# Plain words for every term the ticker or the page uses. Short: one or two sentences.
GLOSSARY = {
    "probe": "A robot mining station sent to this ring system. It has one mind, which wakes once a game day and gives orders to its drones and furnaces.",
    "hive": "A swarm of space ants that already lives here. Its mind doesn't command single ants: it sets how much of the swarm should forage, guard, breed or bank, and the swarm sorts itself out.",
    "RING": "The probe's station, on its own orbit round the giant planet. Drones bring rock here to be melted.",
    "NEST": "The ants' home rock. Nickel only counts for the hive once it is banked here.",
    "nickel": "The metal both sides want. The probe has to melt rock, then refine the alloy, before its nickel counts. The ants just eat ore and bank what's in it.",
    "drone": "One of the probe's torch ships. It flies to a rock, saws off a chunk and tows it home. Drones have crews, and crews get tired.",
    "chunk": "A block of rock a drone saws off and tows home, usually a few hundred tonnes.",
    "furnace": "A big spinning cradle at the station's mirror. Sunlight melts the chunk, the spin flings the heavy metal to the rim and leaves the light slag in the middle.",
    "mirror": "A huge film mirror, kilometres across, that focuses sunlight on a furnace. No sun, no melt.",
    "shadow": "The giant planet's shadow. Every orbit, the station passes through it for a few hours, and the furnaces cool.",
    "refining": "The furnace gives nickel-iron alloy. Refining loops separate the nickel out, and only refined nickel counts toward the probe's goal.",
    "deuterium": "The drones' fuel, sieved out of ring ice. Running low on it is the probe's real clock.",
    "column": "A tower that sieves deuterium fuel out of ice, so the drones can keep flying.",
    "cohort": "A batch of ants travelling together between rocks. They have no engines: they spit pellets of rock to push themselves, so a trip takes days.",
    "pellets": "Rock the ants spit out to push themselves along. Fewer pellets means they can't reach far rocks.",
    "delta-v": "How much change in speed a trip needs, in km/s. Far rocks on other orbits need more.",
    "bored": "The ants have dug into a rock and are eating it from the inside. From outside, it still looks whole.",
    "pile": "Ore and metal the ants keep at a rock before carrying it home. A drone that docks there can scoop it up.",
    "Q-1": "The one rock the arrival survey couldn't explain. Nobody knows what it is until someone lands on it.",
    "ataxite": "A solid lump of nickel-iron, a rare kind of meteorite. Very rich.",
    "morale": "How a drone crew feels. Long shifts, dry trips and stripped rocks make crews sour; a sour crew slows down or refuses to fly.",
    "day": "Each side's mind wakes once every 24 game hours, reads a report of what it knows, writes orders, and goes back to sleep while the orders run.",
    "mind": "A Claude model playing one side. Between wake-ups it sees nothing; it plans from a written report.",
    "CHOFF": "The notation the minds write in: a mood in curly braces, then the thought. It is how they talk to the game and to the next version of themselves.",
    "verified": "A match is saved as its random seed plus every order the minds gave. Replaying those orders gives exactly the same match, down to the gram, so you can check nothing was made up.",
    "rouse": "The game's own word for one wake-up of a mind: day 3 is the third rouse.",
    "race": "Each side has its own goal: the probe must bank a set amount of refined nickel, the hive a set amount at its nest. First to its goal wins.",
}

# Event kinds the ticker never shows: too frequent or only machinery.
QUIET = {
    "refining", "refined", "spit", "burn", "turnover", "coast", "cutting", "chunk_loaded",
    "spun_up", "melted", "disc_formed", "slag_scooped", "casting", "cast", "plan",
    "loop_warm", "loop_cold", "build_cancelled", "cancel_missed", "tug_drive", "tug_idle",
}

ODD_WORDS = {"ataxite": "a solid nickel-iron core, an [[ataxite]]", "dud": "nothing special after all, just rock"}


def load_stream(stem: str) -> list[dict]:
    p = CONSOLE_DATA / f"{stem}.jsonl.gz.b64"
    raw = gzip.decompress(base64.b64decode(p.read_bytes()))
    return [json.loads(line) for line in raw.decode().splitlines() if line.strip()]


def t1(x: float) -> str:
    """Tonnes for people: 1 decimal under 10, whole above, thousands separated."""
    x = float(x)
    if x < 0.05:
        return f"{x * 1000:.0f} kg"
    return f"{x:,.1f} t" if x < 10 else f"{x:,.0f} t"


def rail(r: dict) -> list[float]:
    return [round(r["radius"] / 1000.0), round(r["phase0"], 6), r["n"]]


def score(frame: dict) -> tuple[float, float]:
    p = frame.get("stock_g", {}).get("ni", 0) / 1e6
    h = frame.get("hive") or {}
    hg = h.get("kept_g", h.get("bank_g", 0)) if h else 0
    return p, hg / 1e6


class Narrator:
    """Turns stream lines into ticker entries: {t, side, text, big}."""

    def __init__(self, system: dict):
        self.odd = {r["id"]: r.get("odd") for r in system["rocks"] if r.get("odd")}
        self.seen: set = set()
        self.first_harvest = True
        self.first_dusk = True
        self.last_launch: dict = {}

    def once(self, key) -> bool:
        if key in self.seen:
            return False
        self.seen.add(key)
        return True

    def rock(self, rid: str) -> str:
        return "[[Q-1]]" if rid in self.odd else ("[[NEST]]" if rid == "NEST" else ("[[RING]]" if rid == "RING" else rid))

    def say(self, e: dict):  # noqa: C901 (one branch per kind, flat on purpose)
        k = e["kind"]
        R = self.rock
        if k in QUIET:
            return None
        if k == "dusk":
            if e.get("at") == "RING" and self.first_dusk:
                self.first_dusk = False
                return "P", "[[RING]] slides into the giant's [[shadow]]. The [[mirror|mirrors]] go dark and the furnaces cool until sunrise.", True
            return None
        if k == "dawn":
            return None
        if k == "depart":
            if e["to"] == "RING":
                cargo = e.get("cargo_t") or 0
                return "P", f"{e['ship']} heads home to [[RING]]" + (f" towing a {t1(cargo)} [[chunk]]." if cargo else "."), False
            if e["to"] in self.odd and self.once(("go-odd", e["to"])):
                return "P", f"{e['ship']} sets out for {R(e['to'])}, the rock nobody could explain.", True
            return "P", f"{e['ship']} sets out for {R(e['to'])}.", False
        if k == "arrive":
            at = e["at"]
            if at == "RING":
                return None
            if at in self.odd and self.once(("read-odd", at)):
                return "P", f"{e['ship']} docks at {R(at)} and reads it: {ODD_WORDS.get(self.odd[at], self.odd[at])}.", True
            return "P", f"{e['ship']} docks at {R(at)}.", False
        if k == "chunk_cut":
            return "P", f"{e['ship']} saws a {t1(e['t_'])} [[chunk]] off {R(e['rock'])}, {t1(e['ni_t'])} of it [[nickel]].", False
        if k == "chunk_delivered":
            return None
        if k == "lifted":
            nest = e["rock"] == "NEST"
            if not self.once(("lifted", e["rock"])) and not nest:
                return "P", f"Another cut takes {t1(e['t_'])} more from the ants' [[pile]] at {R(e['rock'])} goes home with the probe.", False
            slag = f" Some of it is slag the ants spat on it to spoil it." if e.get("slag_t") else ""
            return ("P", f"In the same cut, the drone at {R(e['rock'])} takes up {t1(e['t_'])} of loose metal lying there: the ants' [[pile]]. "
                    + ("The hive's bank falls." if nest else "The probe can't tell the metal was the ants'.") + slag, True)
        if k == "nickel_harvested":
            ni = t1(e["ni_t"])
            if self.first_harvest:
                self.first_harvest = False
                return "P", (f"First metal: {e['furnace']} spins the molten chunk, flings the metal to the rim and cuts it free. "
                             f"{ni} of [[nickel]] in iron, still to be [[refining|refined]]."), True
            return "P", f"{e['furnace']} cuts another rim free: {ni} of nickel, still to refine.", False
        if k == "assembled":
            item = e.get("item")
            if item == "drone" or e.get("ship"):
                return "P", f"A new [[drone]], {e['ship']}, rolls out of the yard.", True
            if item == "furnace":
                return "P", f"A new [[furnace]], {e['furnace']}, comes online with its {float(e.get('mirror_km', 4)):g} km [[mirror]].", True
            if item == "column":
                return "P", "A fuel [[column]] comes online: the drones get more [[deuterium]].", True
            if item == "coupled":
                return "P", f"A refining loop is bolted onto {e['furnace']}, running on its spare heat: more nickel [[refining|refined]].", True
            if item == "refinery":
                return "P", f"A new refinery, {e['loop']}, comes online: more nickel [[refining|refined]] per hour.", True
            if item == "scoop":
                return "P", f"{e['furnace']} gets a second slag scoop, so it turns chunks round faster.", False
            return "P", f"A new {item or 'part'} is assembled.", True
        if k == "cohort_launch":
            why = e.get("why")
            route = (why, e["frm"], e["to"])
            last = self.last_launch.get(route)
            if last is not None and e["t"] - last < 12 * 3600:
                return None  # the swarm trickles out in hourly batches: at most one line per route per 12 h
            self.last_launch[route] = e["t"]
            if why == "carry":
                return "H", f"Ants on {R(e['frm'])} start home to [[NEST]] carrying {t1(e.get('cargo_t') or 0)} of metal for the bank.", False
            who = f"{t1(e['workers_t'])} of workers" + (f" and {t1(e['soldiers_t'])} of soldiers" if e.get("soldiers_t") else "")
            if why == "guard":
                return "H", f"A [[cohort]] of soldier ants leaves {R(e['frm'])} to guard {R(e['to'])}.", True
            return ("H", f"A [[cohort]] of ants, {who}, leaves {R(e['frm'])} for {R(e['to'])}, spitting [[pellets]] to push itself.",
                    e["workers_t"] >= 2)
        if k == "cohort_arrive":
            last = self.last_launch.get(("land", e["at"]))
            self.last_launch[("land", e["at"])] = e["t"]
            if last is not None and e["t"] - last < 12 * 3600:
                return "H", f"More ants land on {R(e['at'])}.", False
            return "H", f"Ants land on {R(e['at'])} after {e['hours']:.0f} hours in flight.", e["at"] != "NEST"
        if k == "bored":
            return "H", f"The ants have [[bored]] into {R(e['site'])}. They eat it from the inside now.", True
        if k == "stowed":
            return "H", f"The ants hide {t1(e['t_'])} of metal inside {R(e['rock'])}.", True
        if k == "out_of_reach":
            if not self.once(("oor", e["frm"])):
                return None
            return "H", (f"Ants on {R(e['frm'])} want to move on to {R(e['to'])} but can't: the trip needs {e['need_kms']:.1f} km/s of "
                         f"[[delta-v]] and their [[pellets]] buy only {e['have_kms']:.1f}. They're stuck."), True
        if k == "rock_spent":
            if not self.once(("spent", e["rock"])):
                return None
            return "P", f"{R(e['rock'])} is used up: nothing left on it worth cutting.", True
        if k == "haul_next":
            return "P", f"{e['ship']} moves on from {R(e['spent'])} to {R(e['to'])}.", False
        if k == "grievance":
            why = {"long shift": "too long on shift", "stripped rock": "they flew all that way to a stripped rock",
                   "dry drift": "a drift on dry tanks", "long crawl": "a long slow trip"}.get(e["why"], e["why"])
            return "P", f"{e['ship']}'s crew grumbles: {why}. [[morale|Morale]] {e['morale'] / 10:.0f}%.", False
        if k == "slowdown":
            return "P", f"{e['ship']}'s crew slows down in protest. [[morale|Morale]] {e['morale'] / 10:.0f}%.", True
        if k == "back_to_work":
            return "P", f"{e['ship']}'s crew is back to full speed.", True
        if k == "refusal":
            return "P", f"{e['ship']}'s crew refuses to fly and sits it out at [[RING]].", True
        if k == "refusal_over":
            return "P", f"{e['ship']}'s crew agrees to fly again.", True
        if k == "stood_down":
            return "P", f"{e['ship']}'s crew takes a full rest at [[RING]].", False
        if k == "short_load":
            return "P", f"{e['ship']}'s crew cuts only {t1(e['carry_t'])} of the {t1(e['ordered_t'])} ordered: the tanks won't bring more home.", True
        if k == "wages":
            return "P", f"{e['ship']}'s crew is paid {float(e['ni_kg']):.0f} kg of nickel for overtime.", False
        if k == "tanks_dry":
            return "P", f"{e['ship']} runs out of [[deuterium|fuel]] and drifts.", True
        if k == "froze":
            return "P", f"{e['furnace']}'s melt freezes in the [[shadow]] before it's done.", True
        if k == "lost":
            who = e.get("ship") or e.get("cohort") or "A craft"
            side = "H" if e.get("cohort") else "P"
            return side, f"{who} is lost: {e.get('cause', 'gone')}.", True
        if k == "target_reached":
            return "P", f"The [[probe]] banks {t1(e['ni_t'])} of refined [[nickel]]. It reaches its goal and wins the [[race]].", True
        if k == "hive_target":
            return "H", f"The [[hive]] banks {t1(e['bank_t'])} of nickel at [[NEST]]. It reaches its goal and wins the [[race]].", True
        return None


def build(entry: dict) -> dict:
    lines = load_stream(entry["tape"])
    system = lines[0]
    assert system["type"] == "system"
    end = next(d for d in reversed(lines) if d["type"] == "end")
    nar = Narrator(system)
    ticker, frames, days = [], [], {}
    last_p, last_h = 0.0, 0.0
    hive = system.get("hive") or None
    for d in lines:
        ty = d["type"]
        if ty == "frame":
            p, h = score(d)
            ships = [[s["id"], round(s["x"] / 1000), round(s["y"] / 1000), 1 if s.get("at") else 0,
                      1 if s.get("kind") == "tug" else 0] for s in d.get("ships", [])]
            coh = [[c["id"], round(c["x"] / 1000), round(c["y"] / 1000), 1 if c.get("cargo_g") else 0]
                   for c in (d.get("hive") or {}).get("cohorts", [])]
            sites = {s["id"]: round(s.get("workers_g", 0) / 1e6, 1) for s in (d.get("hive") or {}).get("sites", [])}
            frames.append([round(d["t"]), round(p, 2), round(h, 2), ships, coh, sites])
            last_p, last_h = p, h
        elif ty == "event":
            said = nar.say(d)
            if said:
                side, text, big = said
                ticker.append({"t": round(d["t"]), "side": side, "text": text, "big": big})
        elif ty == "reply":
            day = days.setdefault(d["rouse"], {"t": round(d["t"]), "n": d["rouse"]})
            log = d.get("log") or []
            day[d["seat"]] = {"register": d.get("register") or "", "log": "\n".join(log), "note": d.get("note") or "",
                              "raw": d.get("raw") or ""}
        elif ty == "rouse":
            # the day's close; the next day's replies carry t == this t
            pass
    for n, day in sorted(days.items()):
        ticker.append({"t": day["t"], "side": "day", "day": n, "text": "", "big": True})
    ticker.sort(key=lambda x: (x["t"], 0 if x["side"] == "day" else 1))
    over = end.get("over")
    tape = json.loads((HERE.parent / "tapes" / f"{entry['tape']}.json").read_text())
    index = {e["id"]: e for s in SHELVES.values() for e in json.loads((CONSOLE_DATA / s["index"]).read_text())}
    labels = index[entry["tape"]].get("seat_labels") or {}  # every tape is on one of the console's shelves
    dur = round(end["hour"] * 3600)
    if over:
        who = "probe" if over["winner"] == "P" else "hive"
        verdict = f"The {who} wins in hour {over['t'] / 3600:.0f}, on day {int(over['t'] // 86400) + 1}."
    else:
        verdict = f"The match was set for {end['of']} days and ran out with neither side at its goal."
    rocks = [[r["id"], *rail(r["rail"]), r.get("odd") or ""] for r in system["rocks"]]
    return {
        "id": entry["tape"], "title": entry["title"], "blurb": entry["blurb"],
        "rules": system["rules"], "seed": system["seed"], "mode": system["mode"],
        "seats": {s: labels.get(s) or ("a rule-following stand-in" if tape["seats"].get(s) == "rules" else "a Claude mind")
                  for s in ("P", "H")},
        "goal": {"P": (system.get("target_ni_g") or 0) / 1e6, "H": ((hive or {}).get("target_bank_g") or 0) / 1e6},
        "end": {"verified": bool(end.get("verified")), "winner": (over or {}).get("winner"), "verdict": verdict,
                "P": round(end.get("ni_banked_t", last_p), 1), "H": round(end.get("hive_bank_t", last_h), 1),
                "hash": tape.get("hash", "")},
        "dur": dur, "rouse_h": system.get("rouse_h", 24),
        "giant_km": round(system["giant"]["radius"] / 1000),
        "sun": system.get("sun_dir", [1.0, 0.0]),
        "station": rail(system["station"]["rail"]),
        "nest": rail(hive["nest"]["rail"]) if hive else None,
        "rocks": rocks,
        "frames": frames,
        "days": [days[n] for n in sorted(days)],
        "ticker": ticker,
    }


def glossary_keys(text: str) -> list[str]:
    out, i = [], 0
    while True:
        a = text.find("[[", i)
        if a < 0:
            return out
        b = text.find("]]", a + 2)
        if b < 0:
            return out  # an unclosed mark is plain text
        out.append(text[a + 2:b].split("|")[0])
        i = b + 2


def main(argv: list[str], out: Path = OUT) -> None:
    out.mkdir(exist_ok=True)
    pick = [s for s in STORIES if not argv or s["tape"] in argv]
    for s in pick:
        story = build(s)
        bad = sorted({k for e in story["ticker"] for k in glossary_keys(e["text"]) if k not in GLOSSARY})
        if bad:
            raise SystemExit(f"{s['tape']}: glossary keys missing: {bad}")
        (out / f"{s['tape']}.json").write_text(json.dumps(story, separators=(",", ":"), ensure_ascii=False))
        print(f"{s['tape']}: {len(story['frames'])} frames, {len(story['ticker'])} ticker lines")
    idx = {"glossary": GLOSSARY,
           "stories": [{"id": s["tape"], "slug": s["slug"], "title": s["title"], "blurb": s["blurb"]} for s in STORIES]}
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
