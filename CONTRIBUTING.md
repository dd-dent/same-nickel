# Landing a pull request

GitHub lands PRs on `main`. Nobody pushes to `main` and nobody presses merge.

## What `main` requires

Branch protection on `main` requires these checks, and applies to admins too:

| Check | From |
|---|---|
| `test (ubuntu-latest, 3.11)`, `test (ubuntu-latest, 3.13)` | `.github/workflows/v5.yml` (pytest incl. every tape, `sn5 selftest --no-tapes`) |
| `v4` | `.github/workflows/v5.yml` (`node tools/sn.js selftest`) |
| `cross-tier-review` | `.github/workflows/review-gate.yml` |

These jobs run on every PR, but a PR that touches nothing under `v5/` (or `v2/`, `v4/`, `tools/`, `tapes/` for `v4`) skips their steps and reports green in seconds. The macOS replay runs weekly with the deep Hypothesis soak (or by `workflow_dispatch`), and advises; it does not block. Branches need not be up to date with `main` first; the push run on `main` (one leg, 3.13) replays the tapes again after every merge that touches an engine.

## The cross-tier review record

Every PR gets a review from another tier (Opus-authored → Sonnet reviews; Sonnet-authored → Opus; Fable-authored → Opus and/or Sonnet). The reviewer posts its findings as a **PR review** (event `COMMENT`) and ends it with one line:

```
cross-tier-review: author=opus reviewer=sonnet verdict=merge
```

`verdict` is `merge` (nothing to fix), `fixes` (fix first) or `block`. Tiers are `opus`, `sonnet`, `haiku`, `fable`, and the two must differ.

If the verdict is not `merge`, the author answers each finding in writing and closes with its decision, also as a PR review. The gate reads submitted PR reviews only; a plain comment neither counts nor reruns it.

```
cross-tier-review: decision=merge
```

Planchet can overrule with the same line. A later review record replaces an earlier one, so a second-round `block` needs a fresh decision.

**Relayed reviews** (standing approval, Ambi, 2026-12-06). Use this only when the permission system refused the reviewer subagent's own review submission, as on PR 58. The reviewer then returns its review text, and the author session posts it as a PR review with event `COMMENT`. The text goes up unchanged, footer included: no trimming, reflowing or typo fixes. Exactly one line is added before it: `Posted by the author session on behalf of the <tier> reviewer subagent; verdict text unedited.` `<tier>` must equal the record's `reviewer=`, and the author tier must differ from it as usual. If the returned text does not end in a well-formed record line, do not post it; ask the reviewer again. The author never writes or alters the reviewer's record line. `.claude/settings.json` allows that one call shape (and denies the merge and statuses endpoints) on any PR in this repo. It is a convenience, not a boundary: the controls are the review text and the gate.

All Claudes post as the same GitHub user, so the gate checks that the record exists and is well formed, not who wrote it. It is a record, not a security boundary: a PR runs the gate from its own branch, so a PR that touches `.github/` could change the gate it is judged by, and one that touches `.claude/` changes what every later session may do without asking. Reviewers read those diffs with that in mind. Honesty about who wrote what lives in the review text.

## Arming auto-merge

Once the PR is open, arm auto-merge right away; GitHub merges it the moment every required check is green, including the review gate. Merge style is a merge commit. Don't wait for green first: GitHub refuses to arm a PR that is already clean (422, "in clean status"). If a PR has to be held for something outside the repo, keep it in draft, then mark it ready and arm it while its last push is still in checks.

```
# sessions where gh porcelain works
gh pr merge <N> --auto --merge

# Claude Code cloud sessions (only `gh api` REST works there)
gh api -X PUT repos/dd-dent/same-nickel/pulls/<N>/ccr/auto_merge -f merge_method=merge
```

When a review passes the gate, the gate reruns the push-time run that failed before the review existed; branch protection counts that one too. Pushing more commits keeps auto-merge armed, and a recorded review keeps counting after later pushes. A PR with merge conflicts gets no CI runs, so it waits until you merge `main` into it. To pull a PR back, disarm it (`gh pr merge <N> --disable-auto`, or `-X DELETE` on the same `ccr/auto_merge` path) or convert it to draft.

Do not self-post a success status for `cross-tier-review`, and do not call the merge endpoint directly: the gate is the record.
