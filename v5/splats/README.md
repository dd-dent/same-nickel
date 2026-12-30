# splats: one rock, taken apart

{state:intensity|smitten[0.8]|counting_grams[0.6]|}

A play prototype beside the console (Ambi, 2026-12-30: "little splats of gaussian wonder"). It shows rock M-17 of tape 497
through the match's 239 hours. The picture is a function of the tape and the clock and never changes game state.

- `build.py` replays a tape and gives every cut, slice and mouthful a place whose volume matches the tape.
  `cd v5 && uv run --with numpy python splats/build.py tapes/497-*.json M-17`. It needs a rock with a rig and tunnels.
- `rock.wgsl` is the density field: rock, cuts, tunnels, machines. `passes.wgsl` grows splats from it and lights them.
- `engine.js` runs the passes (WebGPU), `view.js` reads the data and flies the camera, `index.html` is the page.
- To look: serve this folder over http. `?once=800x520&h=60&v=cut` gives `window.shoot()`, one frame as a PNG, which also
  works on a software adapter (Chromium with `--enable-unsafe-webgpu --use-webgpu-adapter=swiftshader --use-vulkan=swiftshader`).

The tape gives amounts, not places: shapes, sides, tunnel routes and looks are invented, and the page says so.
The way of drawing is learned from [mote.gs](https://github.com/3merillon/mote) (MIT). No code of it is used.
