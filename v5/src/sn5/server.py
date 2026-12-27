"""The match server: the narrow door seats sit down through.

One server process per match root: `_live` is per process, so two servers
(say stdio and HTTP) pointed at the same directory can overwrite each
other's tapes. Give each its own root until there is a lock on disk.

Four verbs (plus a list): match_new, report, orders, status. No filesystem,
no execution, nothing a seat can reach but its own report and its own
orders. Persistence is the tape itself: a match on disk is its tape plus
any replies waiting for the rest of the table, and loading one replays it.
"""

import json
import os
import secrets
import threading
from pathlib import Path

from . import cfg
from .match import Match, Refused

MAX_ROUSES = 200


class MatchServer:
    def __init__(self, root=None):
        self.root = Path(root or os.environ.get("SN5_MATCHES", "matches"))
        self.root.mkdir(parents=True, exist_ok=True)
        self._live = {}
        self._lock = threading.Lock()

    # -- storage
    def _path(self, mid):
        if (not isinstance(mid, str) or not 0 < len(mid) <= 64
                or not all(c.isascii() and (c.isalnum() or c == "-") for c in mid)):
            raise KeyError(f"bad match id {mid!r}")
        return self.root / f"{mid}.json"

    def _save(self, mid, m):
        tape = m.to_tape()
        tape["id"] = mid
        tape["pending"] = {s: raw for s, (_, raw) in m.pending.items()}
        tmp = self._path(mid).with_suffix(".tmp")
        tmp.write_text(json.dumps(tape, indent=1))
        tmp.replace(self._path(mid))

    def _get(self, mid):
        p = self._path(mid)  # validate before anything hashes or touches the id
        if mid in self._live:
            return self._live[mid]
        if not p.exists():
            raise KeyError(f"no match {mid!r}")
        tape = json.loads(p.read_text())
        m, problems = Match.replay(tape)
        if problems:
            raise RuntimeError(f"{mid} does not replay: {problems}")
        for seat, raw in tape.get("pending", {}).items():
            if seat in m.pending:  # a rules seat: the replay already wrote it again
                if m.pending[seat][1] != raw:
                    raise RuntimeError(f"{mid}: rules seat {seat} replays a different reply")
                continue
            m.submit(seat, raw)
        self._live[mid] = m
        return m

    # -- verbs
    def match_new(self, seed=None, mode="race", seats=None, rouses=cfg.ROUSES, hooks=True):
        if seed is None:
            seed = secrets.randbits(32)
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed < 2**32:
            raise ValueError("seed must be an integer in 0..2**32-1")
        seats = seats or {"P": "mind"}
        rouses = int(rouses)
        if not 1 <= rouses <= MAX_ROUSES:
            raise ValueError(f"rouses must be 1..{MAX_ROUSES}")
        if mode not in ("race", "sandbox"):
            raise ValueError("mode must be race or sandbox")
        with self._lock:
            mid = f"sn5-{seed}-{secrets.token_hex(3)}"
            m = Match(seed, mode, seats, rouses, hooks=hooks)
            self._save(mid, m)
            self._live[mid] = m
        minds = [s for s, k in seats.items() if k == "mind"]
        return {"id": mid, **m.status(minds[0] if len(minds) == 1 else None)}

    def match_list(self):
        return sorted(p.stem for p in self.root.glob("*.json"))

    def report(self, mid, seat="P"):
        with self._lock:
            m = self._get(mid)
            return m.report(seat)

    def orders(self, mid, seat, text):
        with self._lock:
            m = self._get(mid)
            try:
                m.submit(seat, text)
            except Refused as e:
                return {"ok": False, "refused": e.refusals}
            self._save(mid, m)
            said = {"said": m.said[seat]} if m.said.get(seat) else {}
            return {"ok": True, **said, **m.status(seat)}

    def status(self, mid, seat=None):
        with self._lock:
            return self._get(mid).status(seat)

    def events(self, mid, since_h=0.0, limit=500):
        """Read-only: the world's evidence since an hour, for spectators."""
        with self._lock:
            m = self._get(mid)
            t0 = since_h * cfg.HOUR
            return [e for e in m.world.events if e["t"] >= t0][:limit]
