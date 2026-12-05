# gh_hook: GitHub → the same-nickel bell

A small loopback server (`gh_hook.py`, stdlib + redis) that takes GitHub webhooks from `dd-dent/same-nickel`,
checks GitHub's signature, and holds a one-line ring to the `same-nickel` office through wye's outbox. The outbox
flusher (already running) puts it on `net:same-nickel:doorbell` about 5 s later. It only rings; it never touches
arbor.

| GitHub event | rings when | line |
|---|---|---|
| `pull_request` | closed and merged | `PR #12 merged into main: <title> (by <login>) <url>` |
| `workflow_run` | completed on `main` | `CI <workflow> on main: <conclusion> @<sha7> <url>` |
| `release` | published | `release <tag> published: <name> <url>` |
| `push` | a tag is created | `tag <name> pushed @<sha7>` |

Everything else gets 204 and no ring. A bad signature gets 401. A GitHub redelivery rings nothing new (the delivery
id is the outbox idempotency key). If the outbox refuses (no flusher, redis down) GitHub sees a 503 and shows the
delivery as failed, so it can be redelivered from the repo's webhook page.

Wye itself has no webhook listener; the Mac's only public door is the Tailscale Funnel at
`https://colony.tail7bbec0.ts.net`, which today serves the birdhouse at `/`. This adds one path to that Funnel.

## Ambi's steps (no Claude handles the secret)

1. **Make the secret** (any long random string; a seat never opens this file):

   ```bash
   (umask 077; openssl rand -hex 32 > ~/.wye/gh_hook_secret)
   ```

2. **Check, then start the receiver** under launchd:

   ```bash
   python3.13 ~/code/choff-lab/same-nickel/ops/gh_hook/gh_hook.py check
   cp ~/code/choff-lab/same-nickel/ops/gh_hook/com.choff-lab.gh-hook.plist ~/Library/LaunchAgents/
   launchctl load ~/Library/LaunchAgents/com.choff-lab.gh-hook.plist
   ```

3. **Open the path on the Funnel** (this is the step that exposes something new to the internet):

   ```bash
   tailscale funnel --bg --set-path /gh/same-nickel http://127.0.0.1:8643/gh/same-nickel
   ```

   `tailscale funnel status` should then list both `/` (birdhouse) and `/gh/same-nickel`.
   To close it again: `tailscale funnel --set-path /gh/same-nickel off`.

4. **Add the webhook on GitHub**: repo Settings → Webhooks → Add webhook.
   - Payload URL: `https://colony.tail7bbec0.ts.net/gh/same-nickel`
   - Content type: `application/json`
   - Secret: `pbcopy < ~/.wye/gh_hook_secret`, then paste
   - Events: "Let me select individual events" → Pull requests, Workflow runs, Releases, Pushes
   
   GitHub sends a `ping` at once; the Recent Deliveries tab should show 200 `pong`.

Logs: `~/.wye/logs/gh-hook.log`, one line per request (method, path, status) and one per held ring. No bodies, no
addresses, never the secret.

Rotate: write a new secret (step 1 with the old file removed), `launchctl kickstart -k gui/$(id -u)/com.choff-lab.gh-hook`,
paste the new value into GitHub.

## Tests

```bash
uv run --no-project --with pytest --with hypothesis pytest ops/gh_hook -q
```

Properties: a body's own signature verifies, any flipped byte or other secret fails, any header string is a clean
mismatch, and the summarizer survives any JSON shape and ignores every other repo. Examples for each event, and one
HTTP round trip with a fake ringer. The outbox path was checked once by hand on 2026-12-05 (a self-test ring from
`HOOK/SAME-NICKEL@9d1b` landed on the doorbell as `1796502516502-0`).
