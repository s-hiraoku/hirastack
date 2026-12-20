---
name: create-design-verification
description: Create a source-cited design verification contract and project-local verification skill from all project design documents; prove the generated harness with real behavior and negative controls. Use when the user wants a repo's design documents turned into checks that prove the code still follows them, such as "make our design verifiable" or "tie the tests to the design doc", and the target has no verification contract yet. With an existing contract, use maintain-design-verification or verify-design instead.
---

# Create design verification

Use the hirastack CLI from its repository root. If the target's `CLAUDE.md` or `AGENTS.md` has a `## hirastack` section, use its bundle location, CLI command and listed skills. If it has none, tell the user that `/setup-hirastack` records them once, and resolve them yourself for this run. This is an agent workflow: source discovery is mechanical, interpreting design intent is your responsibility. Read [contract format](../../docs/contract-format.md) and [architecture](../../docs/architecture.md). Resolve these relative to this skill's installed source; a plugin install keeps them two levels up. When this skill was installed alone (for example with `npx skills add`), the CLI and docs are not beside it: run `uvx --from git+https://github.com/s-hiraoku/hirastack@<commit> hirastack` in place of `python3 -m hirastack`, pin one commit and record it, and read the linked docs at that commit on GitHub.

## Discover the project

Read AGENTS.md, existing `.agents/skills`, `.claude/skills`, `.cursor/skills`, README, build/test scripts, actual entry points and repository identity. Reuse a project verify skill when present; do not create a competing feature map. Resolve the target from user context and Git remotes. If several targets remain equally plausible, ask for the missing identity while continuing read-only discovery.

Use `rg --files --hidden` and `git ls-files`, including ignored/private locations only when authorized and appropriate, to locate design material. Cover architecture, ADRs, product specs, protocols, schemas/migrations/config contracts, profiles, security, operations, test plans and historical result documents. Follow referenced local documents. Index vendored method docs separately; explicit exclusion needs a reason. External design references need a recorded revision and access outcome; an unread link is pending. Note binary/PDF/wiki/issue material and the CLI's discovery limits. Do not equate an inventory with review.

Run:

```sh
python3 -m hirastack init --target "$TARGET" --name "$PROJECT" --repository "$ORIGIN" --spec "$BUNDLE/contract.json"
python3 -m hirastack inventory --target "$TARGET" --spec "$BUNDLE/contract.json"
```

`init` writes a draft and refuses overwrite. Both leave the contract file itself out of the documents, so a bundle under `docs/` works; never add it by hand. `inventory --spec` needs hirastack 0.4.1 or later; re-pin an older CLI. Other files in the bundle stay in the inventory and need a review like any document. Read every included document in full. Keep a row per document with purpose, extracted invariants, role and review status. For large projects use read-only source readers per coherent subsystem; the coordinator reconciles their citations and owns all live driving. Never delegate simultaneous driving of a shared app.

## Extract the design

Document the problem and intended user outcome, component responsibilities, trust/authority boundaries, non-goals, state meanings, failure/recovery rules, finite resource/cost limits and invariants that must survive refactoring. Retain the reason each exists. Separate an adopted requirement, a future proposal, a historical observation and an implementation claim. An old fixed pilot must not constrain every later capability without evidence.

Each requirement needs a stable ID, scope, statement, rationale, decision state and exact path/line range with excerpt SHA256. Link to the recorded commit for human reading. Give each document a review summary even if it yields no new principle. Derive requirements from authoritative design and user instructions, not from current behavior just because it passes.

Record contradictory meanings, explicit supersession, subsystem/version differences and unresolved priorities. Later timestamps or longer files alone do not decide authority. Keep both sources and a concrete question for unresolved cases. Do useful independent verification without inventing a decision. User instructions govern implementation intent; preserve evidence of their scope without publishing private conversation content.

## Generate useful verification

Write the contract and its project documents in the target repository (default, e.g. a verification directory beside its verify skill) or in a user-selected verification repo, never inside hirastack. Keep generic mechanisms free of target/product names. Generate or maintain the runtime-native project skill (`.agents/skills/verify-<name>` on Codex) with frontmatter and exact Launch, Doctor, Drive, Evidence, Cleanup and Helpers sections. A skill stored here as an example is not automatically installed in the target.

Map every active requirement to checks; use an honest manual recipe for unautomatable behavior. A manual requirement stays unverified in this CLI. Tests must observe a user/protocol path and relevant side effects. Static import checks establish dependency boundaries only. A success status code, an acknowledgement, a mock response, a running process or a rendered final screen alone cannot prove the state change or side effect the requirement is about. Build a feature map for each public entry point; inherited maps may need a source review before reuse.

Choose existing tests before new harness machinery. Pick the assertion protocol that reads the runner's own totals (see contract format) over `exit` whenever the target's test runner can emit one. Test storage, real protocols and failure boundaries; mock only isolated external authority/services and name the substitution. Include controls that should fail (e.g. a response sent before the state is saved, a missing permission check, a forbidden dependency, missing evidence, zero tests or a skipped case) and harmless cases that should not fail (comments or strings that mention a forbidden name, optional modules the requirement does not cover). State residual false positives/negatives.

Launch must start from isolated empty state; readiness must include usability. Doctor verifies owned instance and identity without changing state. Never commandeer a user process/port. Helpers must be directly invokable, bounded, and document their argv and prerequisites. Cleanup stops only owned processes, removes disposable state, preserves evidence and records uncertain outcomes.

## Prove and hand over

Read the generated commands and their side effects. `--execute` runs trusted arbitrary argv and grants no additional access to a live system.

```sh
python3 -m hirastack audit --target "$TARGET" --spec "$BUNDLE/contract.json"
python3 -m hirastack run --target "$TARGET" --spec "$BUNDLE/contract.json" --out "$NEW_RUN" --execute
```

Run the generated instructions end to end for at least one mapped real path: launch, doctor, action, independent resulting-state observation, evidence, cleanup, evidence-exists check. Run cleanup after failed attempts too and retain their logs. If the target cannot start or cannot be exercised, report the exact blocker and leave the generated skill draft. A stand-in result must list setup, substitutions and unverified real-target behavior.

Report requirement/check coverage, real failures, unresolved decisions, skipped/manual/inaccessible scope and artifact paths. Distinguish a working harness from complete product compliance. Point to maintain-design-verification and verify-design. Do not commit, push, open a PR, merge, deploy or message third parties merely because the skill ran.
