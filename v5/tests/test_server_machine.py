"""A hostile seat at the match server's door, as a Hypothesis state machine.

The seat opens matches, reads reports, sends good and bad orders to real and
made-up matches and seats, and the server process "restarts" now and then.
After every step: nothing but the documented errors escapes, and every match
reloaded from disk is the same match, hash for hash.
"""

import shutil
import tempfile

from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import Bundle, RuleBasedStateMachine, initialize, invariant, rule

from conftest import MACHINE_RUNS as RUNS, MACHINE_STEPS as STEPS, MAX_ROUSES
from sn5.match import state_hash
from sn5.server import MAX_ROUSES as SERVER_MAX, MatchServer
from strategies import GARBAGE, reply

EMPTY = "{state:intensity|waiting[0.5]|}"

BAD_IDS = st.one_of(st.sampled_from(["", "../etc/passwd", "sn5-1-zzzzzz", "a/b", "x" * 300,
                                     "sn5-0-000000.json", " ", "-"]), st.text(max_size=40))


class HostileSeat(RuleBasedStateMachine):
    matches = Bundle("matches")

    @initialize(target=matches, seed=st.integers(0, 2**32 - 1))
    def open_door(self, seed):
        """Every run starts with one match on the table, so orders get exercised."""
        self.root = tempfile.mkdtemp(prefix="sn5-machine-")
        self.server = MatchServer(self.root)
        self.known = {}  # mid -> (status, state hash) as last seen
        # a rules seat beside the mind: its reply waits on disk between rouses,
        # so restarts exercise the pending path as well as the tape
        made = self.server.match_new(seed=seed, mode="sandbox", rouses=MAX_ROUSES,
                                     seats={"P": "mind", "Q": "rules"})
        self._remember(made["id"])
        return made["id"]

    def teardown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def _remember(self, mid):
        m = self.server._get(mid)
        self.known[mid] = (self.server.status(mid), state_hash(m.world))

    @rule(target=matches, seed=st.integers(0, 2**32 - 1), mode=st.sampled_from(["race", "sandbox"]),
          rouses=st.integers(1, MAX_ROUSES))
    def match_new(self, seed, mode, rouses):
        made = self.server.match_new(seed=seed, mode=mode, rouses=rouses)
        assert made["rouse"] == 0 and not made["done"]
        self._remember(made["id"])
        return made["id"]

    @rule(seed=st.integers(0, 9), rouses=st.one_of(st.integers(-5, 0), st.integers(SERVER_MAX + 1, 10**6)),
          mode=st.sampled_from(["race", "sandbox", "duel", "", "RACE"]))
    def match_new_out_of_bounds(self, seed, rouses, mode):
        try:
            self.server.match_new(seed=seed, mode=mode, rouses=rouses)
        except ValueError:
            return
        raise AssertionError(f"accepted rouses={rouses} mode={mode!r}")

    @rule(mid=matches, data=st.data())
    def orders(self, mid, data):
        m = self.server._get(mid)
        hostile = data.draw(st.integers(0, 3)) == 0
        text = data.draw(GARBAGE) if hostile else reply(m.world, data)
        before = self.known[mid]
        out = self.server.orders(mid, "P", text)
        if out["ok"]:
            assert out["rouse"] == before[0]["rouse"] + 1  # one seat: a good reply rouses
        else:
            assert out["refused"]
            assert self.server.status(mid) == before[0]  # a refusal changes nothing
        self._remember(mid)

    @rule(mid=matches)
    def play_out(self, mid):
        """Wait out a match to its end, then knock on the closed door."""
        for _ in range(SERVER_MAX + 1):
            if self.server.status(mid)["done"]:
                break
            assert self.server.orders(mid, "P", EMPTY)["ok"]
        st_ = self.server.status(mid)
        assert st_["done"]
        out = self.server.orders(mid, "P", EMPTY)
        assert not out["ok"] and "match over" in out["refused"][0]
        assert self.server.status(mid) == st_
        self._remember(mid)

    @rule(mid=matches, seat=st.text(max_size=8).filter(lambda s: s not in ("P", "Q")), text=GARBAGE)
    def orders_from_a_stranger(self, mid, seat, text):
        before = self.known[mid]
        out = self.server.orders(mid, seat, text)
        assert not out["ok"]
        assert self.server.status(mid) == before[0]

    @rule(mid=st.one_of(BAD_IDS, st.sampled_from([None, 5, ["a"], b"sn5", 1.5])), text=GARBAGE)
    def orders_to_nowhere(self, mid, text):
        if isinstance(mid, str) and mid in self.known:
            return
        for call in (lambda: self.server.orders(mid, "P", text), lambda: self.server.status(mid),
                     lambda: self.server.report(mid), lambda: self.server.events(mid)):
            try:
                call()
            except KeyError:
                continue
            raise AssertionError(f"{mid!r} answered")

    @rule(seed=st.one_of(st.integers(max_value=-1), st.integers(min_value=2**32),
                         st.sampled_from([True, "7", 1.0])))
    def match_new_with_a_bad_seed(self, seed):
        try:
            self.server.match_new(seed=seed)
        except ValueError:
            return
        raise AssertionError(f"accepted seed {seed!r}")

    @rule(mid=matches, seat=st.sampled_from(["P", "Q", ""]))
    def report(self, mid, seat):
        text = self.server.report(mid, seat)
        assert isinstance(text, str) and text

    @rule(mid=matches, since_h=st.floats(-1e9, 1e9, allow_nan=False), limit=st.integers(0, 50))
    def events(self, mid, since_h, limit):
        assert len(self.server.events(mid, since_h, limit)) <= limit

    @rule()
    def restart(self):
        """A new process on the same root: every match comes back from its tape."""
        self.server = MatchServer(self.root)
        for mid in self.known:
            self._remember_check(mid)

    def _remember_check(self, mid):
        status, h = self.known[mid]
        m = self.server._get(mid)
        assert self.server.status(mid) == status
        assert state_hash(m.world) == h

    @invariant()
    def list_is_what_was_made(self):
        if hasattr(self, "server"):
            assert set(self.server.match_list()) == set(self.known)


HostileSeat.TestCase.settings = settings(settings(), stateful_step_count=STEPS,
                                         max_examples=RUNS)
TestHostileSeat = HostileSeat.TestCase
