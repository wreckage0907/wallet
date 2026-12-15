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

`scripts/check_instruction_contracts.py` and its six self-tests now enforce:

- no tracked statement/archive file extensions or magic signatures;
- no raw `frappe.qb` and no unscoped Wallet `get_all` without an explicit owner filter or
  reviewed single-function exception;
- type annotations on every whitelisted parameter and return;
- no direct `Wallet Settings` single-value reads outside the settings helper;
- no legacy `/app/wallet` routes in frontend/E2E source;
- one version and MIT license across Python and both package manifests.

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

Pending evaluation.
