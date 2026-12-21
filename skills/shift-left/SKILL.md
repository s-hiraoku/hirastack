---
name: shift-left
description: When the user corrects the agent or says "shift left", do not stop at fixing the immediate output. Move the prevention into the mechanism that will catch the same mistake next time, write it there, verify it by reading it back, and report the fix and the mechanism separately. Use when the user says "shift left", or corrects a mistake that could plausibly recur.
---

# Shift left

The cue comes from Lauren Tan: whenever you find yourself correcting your agent, tell it to "shift left". A correction that only fixes this instance will be needed again. The point is to move the prevention earlier, into the place where the mistake gets caught before it reaches the user.

## The procedure

1. Name what was fixed and why it happened, in one sentence. If the cause is not clear, say so instead of inventing one.
2. Choose where the prevention belongs:
   - A fact or preference about the user or the project: the memory or notes file the agent already keeps for that.
   - How the work is done in this workspace: the agent instructions file (`AGENTS.md`, `CLAUDE.md`, or the project's equivalent).
   - A procedure that will be repeated: a skill.
   - Something a machine can detect: a hook, a lint rule, a test, a verification check, or a scheduled job.
   Prefer the strongest mechanism that fits. A check that fails loudly beats a sentence the agent may or may not read.
3. Actually write or implement it there, then read it back to verify it landed. Saying "noted" without writing anything is not shifting left.
4. Report two things separately, briefly: what was fixed this time, and where the mechanism was placed.

## Limits

- A one-off circumstance does not need a mechanism. If the user says a memo is enough, leave it as a memo and do not push it into rules, skills, or checks.
- Do not widen the fix beyond the mistake that was corrected. A correction about one project is not a rule for every project unless the user says so.
- Follow the project's own rules for where changes land. If the project requires a branch and a pull request, the mechanism goes through a branch and a pull request.
- If the right home is genuinely ambiguous, ask one short question with the candidate homes, then write it once the user picks.
