---
name: shift-left
description: Turn an agent correction into a durable prevention mechanism. Use when the user says "shift left" or corrects a mistake that could plausibly recur. Fix the immediate output, then prevent the same mistake at the earliest effective point within the authorized scope; verify the mechanism and report the two separately. Do not invoke for a one-off correction or a memo-only request unless the user explicitly asks for shift left.
---

# Shift left

The cue comes from Lauren Tan: whenever you find yourself correcting your agent, tell it to "shift left". A correction that only fixes this instance will be needed again. The point is to move the prevention earlier, into the place where the mistake gets caught before it reaches the user.

## The procedure

1. Correct the immediate mistake within the user's requested scope. Name what was fixed and why it happened, in one sentence. If the cause is not clear, say so instead of inventing one. Read the relevant sources and existing safeguards; do not turn a symptom or a conflicting assumption into a rule.
2. If the correction is reusable, choose the mechanism that catches that class of mistake:
   - A fact or preference about the user or the project: the memory or notes file the agent already keeps for that.
   - How the work is done in this workspace: the agent instructions file (`AGENTS.md`, `CLAUDE.md`, or the project's equivalent).
   - A procedure that will be repeated: a skill.
   - Something a machine can detect: a hook, a lint rule, a test, a verification check, or a scheduled job.
   Prefer the strongest mechanism that fits the actual failure. An existing test of product behavior does not prevent an agent from misdescribing that behavior. Extend an existing safeguard rather than duplicate it.
3. Establish authority before writing. Implicit invocation, or the phrase "shift left" alone, does not grant extra permissions. Only make durable changes within the current task's authorized scope and the target project's rules. In a read-only task or when write permission is absent or unclear, propose the mechanism and wait for authorization; do not write it first. Adding automatic execution (such as a new hook or scheduled job) or changing global/shared settings requires explicit authorization for that change; do not activate it first. A request for a correction alone is not authorization to change unrelated files or settings.
4. Actually write or implement the authorized mechanism, then read the changed artifact back to verify it landed. For a memory, instruction or skill, also check that it is stored in the intended scope and is available to the future task that needs it, where this can be observed. Saying "noted" without writing anything is not shifting left.
5. For a machine-checkable mechanism, prove it catches the original mistake: in a safe isolated fixture or copy, run a negative example and show it fails for the expected reason, then run a correct example and show it passes. Confirm the check is actually executed through the intended test runner, CI, hook or other entry point, not merely declared. Do not alter live product data or leave a regression in the working tree. If any proof or read-back cannot be performed, report exactly what is unverified; creation or read-back alone is not proof of prevention.
6. Report two things separately, briefly: what was fixed this time, and where the mechanism was placed (with its verification evidence, or why it is proposed, blocked or unverified).

## Limits

- A one-off circumstance does not need a mechanism. If the user says a memo is enough, leave it as a memo in the authorized location and do not push it into rules, skills, or checks.
- Do not widen the fix beyond the mistake that was corrected. A correction about one project is not a rule for every project unless the user says so.
- Follow the project's own rules for where changes land. If the project requires a branch and a pull request, the mechanism goes through a branch and a pull request, subject to the user's commit, push, PR and merge authorization.
- If the right home is genuinely ambiguous, ask one short question with the candidate homes, then write it once the user picks and the change is authorized.
