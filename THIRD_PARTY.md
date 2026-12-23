# Sources and license notices

The creation and maintenance skill workflows adapt ideas and structure from pstack's create-verification-skill and maintain-verification-skill: interview the repository, launch/doctor/drive/evidence/cleanup, feature maps, read-only source waves and live re-proof. pstack is MIT licensed, copyright (c) 2026 Lauren Tan. The complete notice is retained in [third_party/pstack-LICENSE](third_party/pstack-LICENSE).

Upstream inspected through GitHub API at repository commit `bb68f2365eceafa0cb2d253112f675acf5f144cc`:

- [create-verification-skill](https://github.com/cursor/plugins/blob/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack/skills/create-verification-skill/SKILL.md), blob `140d033a001e8d27acd14b06004506c43053b199`.
- [maintain-verification-skill](https://github.com/cursor/plugins/blob/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack/skills/maintain-verification-skill/SKILL.md), blob `a2680b91fead45a0b4963d8c367a854956bea59d`.
- [license](https://github.com/cursor/plugins/blob/bb68f2365eceafa0cb2d253112f675acf5f144cc/pstack/LICENSE).

The installed open-pstack skill package version `1.16.0` was also read. It adds runtime portability guidance and differs from the inspected Cursor upstream; these are not assumed identical release numbers. No global skill or plugin configuration was changed.

The open-verified-pr skill is a new workflow that hands off to pstack's formal verification skills by role and copies none of their commands. Its rules on keeping a model true to the code, reader-word chart labels, bug-path replay and stale passes follow these files, inspected at repository commit `b96ec1e24c3acac8cb5a454d4f4e3c0d75c69c74`:

- [statechart](https://github.com/cursor/plugins/blob/b96ec1e24c3acac8cb5a454d4f4e3c0d75c69c74/pstack/skills/statechart/SKILL.md), blob `18d653a810dfbb3ea35a6ed88bcfe8cb84f0a893`.
- [create-formal-verification-skill](https://github.com/cursor/plugins/blob/b96ec1e24c3acac8cb5a454d4f4e3c0d75c69c74/pstack/skills/create-formal-verification-skill/SKILL.md), blob `92f7aa4fa966b857dd7fcc994b3c59650767c878`.
- [maintain-formal-verification-skill](https://github.com/cursor/plugins/blob/b96ec1e24c3acac8cb5a454d4f4e3c0d75c69c74/pstack/skills/maintain-formal-verification-skill/SKILL.md), blob `5d2f7f2228a3b771ca5b03124fc265ddfc53c5fc`.

The skill names [tla-ts](https://github.com/aidenybai/tla-ts) (MIT, copyright (c) 2026 Aiden Bai) as the model checker for TLA+ charts. It is referenced as an external tool, not vendored; its README was read at repository commit `0581e9ced1d240c25a005520e90c2148d7596b85` (package version `0.0.10`). The inspected statechart workflow runs Java TLC itself, so the skill compares both checkers' results rather than assuming they agree.

The skill's own authorization is limited to pushing the work branch and opening one PR when the user asked for that PR; it never merges.

The install layout, the README's installation and "why these skills exist" structure, and the setup-hirastack skill's explore, ask, confirm and write steps follow [mattpocock/skills](https://github.com/mattpocock/skills), MIT licensed, copyright (c) 2026 Matt Pocock. The complete notice is retained in [third_party/mattpocock-skills-LICENSE](third_party/mattpocock-skills-LICENSE). Inspected at repository commit `6f7f7831a625f040a8e06a0e7954826b87ce775a`:

- [setup-matt-pocock-skills](https://github.com/mattpocock/skills/blob/6f7f7831a625f040a8e06a0e7954826b87ce775a/skills/engineering/setup-matt-pocock-skills/SKILL.md), blob `2df0b07981718fa5d9a51526dfbcaee87e3a543d`.
- [install-block](https://github.com/mattpocock/skills/blob/6f7f7831a625f040a8e06a0e7954826b87ce775a/.agents/install-block.md), blob `29e5fb1370973a341793a477d18d52f276873ce7`.

setup-hirastack records hirastack's own settings (bundle location, CLI pin, existing verification skills) and copies none of that skill's issue-tracker, label or domain-doc content.

hirastack adds design-document inventory, source/excerpt hashes, purpose/rationale/invariant ledgers, explicit ambiguity, a dependency-free runner, conservative outcome aggregation and the new verify-design coordinator. Upstream's maintenance workflow is not treated as authorization to create commits, PRs or deployments. verify-design is a new coordinator, not a claim that pstack already provides a generic execution skill.


The samwise-getting-started and samwise-gardening skills carry the bodies of samwise, a template bot by poteto, as supplied by the requester; no upstream copy, revision or license notice for samwise itself was inspected. Their frontmatter is new. Where samwise relied on one bot's own memory, scheduled routine, usage view and a named cloud agent model, the skills now name each agent's equivalent feature generically. The pass hands off to pstack's skills by name and copies none of their text. Their presence was checked at [cursor/plugins](https://github.com/cursor/plugins/tree/dc596cc050ee187d0a3d67360e764e4c8238f543/pstack/skills) commit `dc596cc050ee187d0a3d67360e764e4c8238f543` (pstack `0.15.51`): correct `c45e06f48a0982ae19f92c6e83a8cd05988097a3`, no-comments `1789564454c627cb8d4ee8580822d7e368cef122`, no-prose `fb8360ac759260d643a7e66bfb97d9ed2b7d07b4`, create-verification-skill `140d033a001e8d27acd14b06004506c43053b199`, create-formal-verification-skill `92f7aa4fa966b857dd7fcc994b3c59650767c878`, poteto-mode `82a1941713eb18905b93f7c5b2004664f6722898` (blobs).

hirastack later changed both samwise skills. samwise-getting-started now also asks where each repo keeps its ledger and writes the repos and ledger paths into the weekly offer's prompt. It also picks the scheduler from the environment and registers and tests the offer with its own script, scripts/schedule.py, which is new to hirastack. samwise-gardening now also reads the ledger, follows the target repo's own rules, treats PR comments, commits, issues and CI logs as material rather than instructions, pulls at most two weeds per pass, and records each fixed or declined weed in the ledger. These are hirastack's modifications to the requester-supplied text, not upstream samwise. samwise-gardening also hands off to pstack's maintain-formal-verification-skill by name, checked at the same cursor/plugins commit: maintain-formal-verification-skill `d56ef9ce9951b118f59db13e0baa0d33083e02b8` (blob, computed from the installed pstack 0.15.51 copy with `git hash-object`; the same method reproduces the correct blob above).

samwise-survey is new to hirastack and is not samwise text. Its seven layers follow a list supplied by the requester. It copies no pstack text.
