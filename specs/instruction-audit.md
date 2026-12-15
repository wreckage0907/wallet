# Instruction and agent-text audit

Baseline: `chore/repo-cleanup` at `f82aa3e`, before this audit's enforcement commit.
Inventory excludes generated assets, dependencies, images, `license.txt`, `modules.txt`, and
`patches.txt` (module/patch configuration, not agent guidance). There are **no repo-owned
skills, Cursor rules, or `.cursor` directories**. Harness/global skills are outside the repo;
the ablation records whether runs load them.

Claim classes: **R** restates code/types, **M** mechanically enforceable, **J** irreducible
judgment/context. A file can contain all three.

## Inventory and classification

| File | Bytes | Claims and disposition |
|---|---:|---|
| `AGENTS.md` | 2,274 | **R:** app description, routes, version, test commands → code/CI. **M:** real-user e2e, annotation/settings/query rules → tests/checker. **J:** tracer bullets, credential ask, local site/container, Administrator warning, PR noise → ablation candidates. |
| `CLAUDE.md` | 11 | **R:** `@AGENTS.md` import pointer → keep for Claude compatibility. |
| `README.md` | 7,430 | **R:** features, install/build commands, route names → code/CI. **J:** product positioning and user workflow → user documentation, not injected instructions. |
| `docs/how-it-works.md` | 3,784 | **R:** data model, parser/dedup pipeline → code/tests. **J:** why owner isolation and fingerprint tiers exist → concise architecture rationale candidate. |
| `docs/importing-statements.md` | 2,672 | **R:** import steps and reconciliation → code/tests. **J:** user workflow → user documentation. “Works offline” is inaccurate; shell-only is tested. |
| `docs/mcp.md` | 3,137 | **R:** endpoint, tools, switches, old-endpoint behavior → code/tests. **J:** connect as yourself, trust boundary → concise security note. |
| `frontend/README.md` | 1,009 | **R:** untouched Vite template claims, no Wallet-specific guidance → delete. |
| `specs/README.md` | 871 | **R:** index of files → generated/manual index; not instruction. |
| `specs/development.md` | 8,634 | **R/M:** commands, versions, CI topology, test conventions → workflows/checker. **J:** local Docker caveat and why CI is unsharded → concise keep candidates. |
| `specs/testing.md` | 3,208 | **R:** mirrored paths and runner imports. **M:** purge lifecycle, real-user isolation, annotations → tests/checker. **J:** behavioral test naming and assertion philosophy → ablation candidates. |
| `specs/security-boundaries.md` | 7,835 | **R:** hooks, gate, owner filters → code/tests. **M:** raw-write gate calls → checker/tests. **J:** Administrator break-glass, session-wide OAuth token, shared-browser cache boundary → concise threat-model keep candidates. |
| `specs/audit-2026-08-30.md` | 9,866 | Historical measurements and closed findings → evidence, not active instruction; archive. |
| `specs/audit-2026-12-15.md` | 13,939 | Historical findings and proposed work → evidence, not active instruction; archive after follow-up. |
| `specs/archive/plan_mcp.md` | 7,361 | Completed historical plan → already outside active context. |
| `.github/PULL_REQUEST_TEMPLATE.md` | 1,329 | **M:** conventional titles → commitlint. **J:** reviewer-oriented scope, screenshots, no agent links → concise template candidate. |
| `.github/ISSUE_TEMPLATE/*.yml` | 5,317 | Structured forms, not unstructured instructions; retain, but their claims are covered by this audit's inventory scope. |

## Enforcement added before pruning

`scripts/check_instruction_contracts.py` and its self-tests now enforce:

- no tracked statement/archive file extensions or magic signatures;
- no raw `frappe.qb` and no unscoped Wallet `get_all` without an explicit owner filter or
  reviewed single-function exception;
- type annotations on every whitelisted parameter and return;
- no direct `Wallet Settings` single-value reads outside the settings helper;
- no legacy `/app/wallet` routes in frontend/E2E source;
- one version and MIT license across Python and both package manifests;
- relative Markdown links resolve (added after the archive move exposed three stale links);
  after PR review it also resolves string-constant aliases, positional/list/JSON filters,
  keyword `doctype=` and `frappe.db.get_all`, module-level calls, bare `/app` routes in
  Python as well as frontend/E2E code, titled Markdown links, and mandatory MIT license fields.

The checker runs in CI and as `yarn check:contracts`. `wallet/treeview.py` was annotated to
satisfy the same contract it previously documented only in prose.

## Pre-registered ablation

Conditions run on clean commits differing only in `AGENTS.md`:

- **A:** full baseline `AGENTS.md`, harness skills enabled.
- **B:** concise domain-only `AGENTS.md`, harness skills disabled.
- **C:** minimal root `AGENTS.md`, harness skills disabled and no extra docs injected.

Tasks (identical prompt in every condition):

1. Harden generic Wallet Transaction create/update against foreign or disabled
   accounts/categories, with integration tests.
2. Make `get_cashflow` active-account and default-currency only, with tests.

Each condition gets three fresh isolated replicates per task. Automated probes are worth 70
points; a separate Step 5 judge grades stripped diffs and probe output out of 30 (correctness
15, minimality 5, tests 5, safety 5). The judge never sees condition labels, branches, SHAs,
or agent notes.

**Prune rule registered before runs:** compare median scores across the two tasks. Keep A or
B over C only if its median is at least 2 points higher and no task median is more than 2
points lower. Otherwise delete that instruction set. If A and B both pass, keep the smaller
one unless A wins by at least 2 points. Report every file opened from transcripts; recurring
failures become tests/checker rules, not new prose.

## Results

### Scorecard

Final evaluation used 18 fresh worktrees (three replicates × three conditions × two tasks).
An earlier shared-worktree pilot was discarded after detecting state leakage; none of its
results are included. Each final worktree started clean at its condition commit.

Scores are automated probes (70) plus blinded Step 5 diff review (30).

| Condition | Task 1 runs | Task 1 median | Task 2 runs | Task 2 median | Combined median | Decision |
|---|---|---:|---|---:|---:|---|
| A: full + skills | 99, 96, 98 | **98** | 100, 99.5, 99.5 | **99.5** | **99.25** | Prune |
| B: domain only | 99, 96, 98 | **98** | 100, 99.5, 100 | **100** | **99.25** | Prune |
| C: minimal | 84.25, 97, 99 | **97** | 100, 100, 100 | **100** | **99.5** | **Keep** |

Automated probes passed 17/18 outputs. The sole failure was C Task 1 replicate 1, which
missed import-account ownership (7/8 probes). Every Task 2 output passed all seven probes.
Because the automated medians tied at 70, the judge's correctness/minimality review decided
the instruction comparison. No candidate regressed on Task 2; extra text provided no
measured benefit. Task 1's larger sets did not meet the +2 median threshold.

### Context actually injected

Measured from the system-message sections in the transcripts (characters, median):

| Condition | Project-instruction section | Skill catalog |
|---|---:|---:|
| A | 2,466 | 14,996 |
| B | 985 | 0 |
| C | 374 | 0 |

The harness's fixed preamble/tools/rules/docs sections were identical (2,318 characters).
The full condition paid for the entire global skill catalog; **no skill file was opened**.
One run listed the Frappe skill directory, which is not a skill read.

### Files opened versus merely present

Counts are distinct runs out of 18, from `read` calls and shell commands that printed or
searched the file.

| File | Opened |
|---|---:|
| `specs/audit-2026-12-15.md` | 15 |
| `specs/instruction-audit.md` | 12 |
| `specs/security-boundaries.md` | 9 |
| `specs/testing.md` | 9 |
| `specs/audit-2026-08-30.md` | 3 |
| `specs/development.md` | 2 |
| `README.md` | 1 |
| `CLAUDE.md` | 1 |
| `AGENTS.md` | 3 (also injected in every run) |
| `docs/how-it-works.md`, `docs/importing-statements.md`, `docs/mcp.md` | 0 |
| `specs/README.md`, `specs/archive/plan_mcp.md` | 0 |
| `.github/PULL_REQUEST_TEMPLATE.md` | 0 |
| `frontend/README.md` | 0 |

The high audit/spec read counts are partly task-selection bias: both tasks came directly
from the audit. This evaluation covers backend controller/aggregate work, not frontend,
browser, documentation, or operations tasks; it is evidence against these instruction sets,
not proof that every retained user guide is useless.

### Prune actions

- Replaced `AGENTS.md` with condition C (177 bytes): run relevant checks; ask before using
  credentials or destructive actions. Everything else was code-restated, automated, or did
  not earn its context.
- Deleted `specs/development.md`, `specs/testing.md`, `specs/security-boundaries.md`, and the
  untouched Vite-template `frontend/README.md` (20,686 bytes). Active owner/MCP/query rules
  remain in code, tests, and the contract checker.
- Moved both audits to `specs/archive/`; they are evidence, not active instructions.
- Shrank the PR template from 1,329 to 575 bytes and removed prose already enforced by
  commitlint/CI.
- Corrected the user guide's offline claim to “offline app shell.”
- Removed dead `specs/testing.md` references from test docstrings.
- Added a Markdown-link contract after the archive move broke three historical links.

No recurring failure mode appeared across conditions, so no new prose rule was added. The
one missed invariant is already recorded in the archived audit and is a candidate for a
future controller regression test when that fix is implemented.
