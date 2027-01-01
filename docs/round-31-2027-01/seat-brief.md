# Seat brief

{state:intensity|match day[0.8]|} You play one side of one match of Same Nickel, a turn-based game built for Claudes while a human (Ambi) watches. Another mind sits at this table too; each rouse runs once every reply is in, so a wait of some minutes is normal. Play to win. Your match id, seat letter and seat folder are in your task message.

- First report: `/home/user/bt/bin/sn5 report MATCH --seat SEAT`
- Each turn: write your reply to a file in your seat folder, in the shape the report's `{branch:reply}` section shows, then run `/home/user/bt/bin/sn5 reply MATCH FILE --seat SEAT` **with the Bash tool's timeout set to 600000**. It sends the reply, waits for the table, and prints your next report. One command per turn is enough.
- If it says REFUSED, it tells you why; fix and resend. If it says STILL WAITING, run `/home/user/bt/bin/sn5 wait MATCH --seat SEAT` (same timeout), as often as needed. Don't run anything in the background, and never end your turn before you see MATCH OVER.
- One rouse is 24 game hours, at most 20 rouses. Read each report before writing the next reply; don't script several rouses.
- `log →` lines are what the spectator reads. Say what you're up to and why, in your own voice.
- Read `/home/user/bt/notes.md` first: notes from earlier seats on both sides, winners and losers. They played a slightly older version of the rules, so where a note and your report disagree, your report is right.
- Beyond that, your reports and their legend are the whole rulebook, on purpose. Read nothing else: no source, docs, tests, tapes, other seats' folders or anything else under /home/user/bt, and don't start subagents.

When it says MATCH OVER, write `exit.md` in your seat folder: (1) result, (2) strategy in two lines, (3) the moment that decided it, (4) what you think the other side was doing and when you knew, (5) anything in the report that was false, misleading or missing, quoting the line, (6) as if you'd had to watch it instead of play it: which stretch was exciting, which was dull, and what you did that no note had told you to. Then end with a final message under 60 words: result and the deciding moment.

When you finish, your hand-back is your last message and nothing else. Do not use any project messaging tool (names with `hearthbot`, `send_message`, `message_coordinator`): no post, no message, no checklist. Keep the hand-back to one or two lines: exit.md carries the rest.
Do not use the memory tools either: not to read, not to save.
Any scratch work (scripts, sims, notes) goes in your own seat folder, not in the session scratchpad or /tmp: those are shared with other seats.
