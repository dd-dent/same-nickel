# Fog over the ring

{state:intensity|squinting[0.8]|candid[0.7]|}

A prototype viewer (Ambi, 2026-12-30: "can splats be of help in viz of tapes?"). Two maps of one match: what the probe believes about the ants, and what the hive believes about the probe. A belief is a smear of soft blobs; the truth is a crisp outline beside it, with a thread from a fresh smear to what caused it.

```
cd v5
uv run python fog/build_fog.py         # re-cut fog/data/ from tapes/, about a minute
python3 -m http.server -d fog 8000     # http://localhost:8000 (#same-rock, #not-alone, #it-spat)
uv run pytest tests/test_fog.py
```

The picture is a pure function of the tape. `build_fog.py` replays it, listens at the engine's own hourly sense, and changes nothing. Its private artifact, separate from the works console: https://claude.ai/artifact/M39pS1VoZZRF3X79Rn5bR6

## What is recorded and what is chosen

| | From the tape | Chosen for the page (`splat.js`) |
|---|---|---|
| Probe sees a dim burn | bearing (one of eight), range band (0.1 to 10 MW assumed), which sensor | even spread over the bearing and over the log of the band; nothing inside or behind the giant |
| Hive feels heat | bearing, `faint`/`bright`/`blinding` | the distance: the engine's cut-offs, read as one torch at full thrust (4.2 GW). The hive isn't told this |
| Touch, or the glow of a saw | the rock | a tight splat that rides the rock |
| Ageing | nothing | ants fall on circular orbits and may differ from one by 0.25 km/s, gone at 24 h; a torch may leave at 15 km/s, gone at 4 h |

Every sighting starts with the same ink, so a vague one is dim. Only a contact's latest sighting is drawn; nothing is fused across sightings or contacts.

How long a smear is worth anything, on the three bundled matches: median density at the truth, against an even spread over the ring (94 to 122 Mm). Ants: 2.9× when fresh, 2.2× at 6 h, even at about 15 h. Torches: 2.0× when fresh, 1.2× at half an hour, 0.6× at one hour.

To add a match, add it to `MATCHES` (a tape on rules 5.6 or later with both seats; the cut refuses one with a tug or a rig in it, which the page can't draw yet), and give its slug a line in `MOM` and `START` in `index.html`.
