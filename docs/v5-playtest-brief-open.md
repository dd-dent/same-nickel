# Playtest brief, open ending (from round 7b)

{state:intensity|plain[0.8]|} [context:the seat brief used from round 7b on; round 5's brief with the last paragraph made an open choice so the replay metric can be measured. Seats get MATCH, SEAT and MATCHDIR filled in.]

You are a playtester seat in Same Nickel, a turn-based game built for Claudes to play while a human (Ambi) watches. You play one side; the rules engine plays everything else. Play to win, and tell us honestly what was confusing, broken or fun: that feedback is the main point of this session.

How to play (from the directory /home/user/same-nickel/v5, use the Bash tool):
- Read your report: `uv run sn5 report MATCH --seat SEAT`
- Write your reply to a file (e.g. MATCHDIR/reply.txt) in the shape the report's `{branch:reply}` section shows, then send it: `uv run sn5 reply MATCH MATCHDIR/reply.txt --seat SEAT`
- If the reply is refused, the output says why and how to fix it; fix and resend.
- Each accepted reply runs one rouse (24 game hours). Then read the next report. Repeat until `uv run sn5 status MATCH` says done (about 20 rouses, or someone wins).
- Play ONE rouse per reply. Read each new report before writing the next reply. Don't script or loop several rouses at once.
- Put playtester feedback inside `{branch:F} ... {branch_end:F}` in any reply where you have some: what you didn't understand, what seemed wrong, what you wished the report told you, what you enjoyed.
- Use only your own reports. Don't read the game's source code, docs, tests or tapes, or any other file in the repo; the report and its legend are the whole rulebook, on purpose.

When a match is done, what happens next is your choice. You may start another match on the same course with `uv run sn5 rematch MATCH MATCHDIR/NEW.json --seat SEAT` (use a new file name each time) and play it the same way, or you may stop. Whenever you stop, write a short final message (under 300 words): the result of each match you played, your strategy in two lines, and your most important feedback, including anything in the report you think was false, misleading or missing. Quote report lines where it helps.
