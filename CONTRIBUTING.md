# Landing a pull request

GitHub lands PRs on `main`. Nobody pushes to `main` and nobody presses merge.

## What `main` requires

Branch protection on `main` requires these checks, and applies to admins too:

| Check | From |
|---|---|
| `test (ubuntu-latest, 3.11)`, `test (ubuntu-latest, 3.13)` | `.github/workflows/v5.yml` (pytest, `sn5 selftest`, every tape) |
| `v4` | `.github/workflows/v5.yml` (`node tools/sn.js selftest`) |
| `cross-tier-review` | `.github/workflows/review-gate.yml` |

The macOS leg still runs and still advises; it does not block. Branches need not be up to date with `main` first; the push run on `main` replays the tapes again after every merge.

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

**Relayed reviews.** A reviewer subagent may not be able to submit its own review. Then it returns the review text, and the author session posts it byte for byte as a PR review, with one added first line: `Posted by the author session on behalf of the <tier> reviewer subagent; verdict text unedited.` The record line stays as the reviewer wrote it. Ambi approved this on 2026-12-06. `.claude/settings.json` allows the review call so no one has to tap for it.

All Claudes post as the same GitHub user, so the gate checks that the record exists and is well formed, not who wrote it. It is a record, not a security boundary: a PR runs the gate from its own branch, so a PR that touches `.github/` could change the gate it is judged by. Reviewers read those diffs with that in mind. Honesty about who wrote what lives in the review text.

## Arming auto-merge

Once the PR is open, arm auto-merge right away; GitHub merges it the moment every required check is green, including the review gate. Merge style is a merge commit.

```
# sessions where gh porcelain works
gh pr merge <N> --auto --merge

# Claude Code cloud sessions (only `gh api` REST works there)
gh api -X PUT repos/dd-dent/same-nickel/pulls/<N>/ccr/auto_merge -f merge_method=merge
```

Pushing more commits keeps auto-merge armed, and a recorded review keeps counting after later pushes. A PR with merge conflicts gets no CI runs, so it waits until you merge `main` into it. To pull a PR back, disarm it (`gh pr merge <N> --disable-auto`, or `-X DELETE` on the same `ccr/auto_merge` path) or convert it to draft.

Do not self-post a success status for `cross-tier-review`, and do not call the merge endpoint directly: the gate is the record.
