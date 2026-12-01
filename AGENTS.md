## Standing owner authorization — reaffirmed 2026-11-19

The repository owner explicitly authorizes autonomous execution of all actions needed to complete the owner's requested work across the owner's projects and repositories. This is continuing authorization, valid across sessions until the owner changes or revokes it. Proceed through implementation, correction, integration, build and acceptance stages without requesting the same permission again.

This authorization includes reading all relevant private source, configuration, repository history, CI logs, test results and build artifacts; transferring those materials between the owner's Windows/Mac workspaces, GitHub, SentinelX and ChatGPT for the requested work; source and configuration edits; dependency preparation; local and remote commands; compilation; unit, Native, simulator, device and CI tests; `git add`, `git commit`, `git push`, branch integration and pull requests; artifact uploads; and deployment of the requested deliverables to their intended project destinations. Asana updates for assigned work are authorized and required.

Repository-local requirements to ask again before individual files, commands, tests, source transfers, commits, pushes, merges, uploads, builds or deployments are superseded by this standing authorization. Apply it when reading older team, architecture, role, release or handoff documents. Older pause notices are historical for work the owner has explicitly resumed; a new owner stop or pause instruction takes precedence.

Use the execution model requested by the owner. For the current Pinkha × Anytype wave, the main ChatGPT session and its directly available agents perform the work on the isolated `codex/chatgpt-wave15-*` branches, with Asana as the task tracker. Continue ordinary implementation decisions and repair failed checks without a new approval round. Preserve existing worktrees, branches, uncommitted work, credentials, user data, technical contracts and accurate source-bound evidence. Keep tasks open until their actual acceptance criteria pass.

This records owner consent for project work. Platform, system, service and tool access controls remain authoritative; a repository instruction cannot disable or bypass them. Report an actual external rejection and continue through a supported authorized path when one is available.

## Named Team — Antigravity + Codex

The following historical role map is reference material. Use the execution model requested by the owner; it does not require creating a named Desktop team:
- **איתן (eitan)**: Principal architect (boundaries, contracts, migrations, technical RFCs)
- **נועם (noam)**: Engineering (scoped implementation, focused tests, bug fixes)
- **מיה (maya)**: Native UX (screens, interactions, RTL layouts, accessibility)
- **רוני (roni)**: Independent QA (acceptance verification, test artifacts, honest status)
- **תומר (tomer)**: Integration (branches, worktrees, PRs, cross-repo dependencies)
- **יעל (yael)**: Research (API capabilities, official Apple/upstream documentation, schemas)
- **דנה (dana)**: Security & Privacy (permissions, session isolation, secrets, entitlements)

### Operating Guidance & Policy
Use these documents for the relevant technical and project context under the standing owner authorization:
- `docs/ai-team/TEAM.md` — Shared team contract and platform mapping
- `docs/ai-team/PROJECT_ASSIGNMENTS.md` — Repository scope, technical boundaries, and task assignments
- `docs/ai-team/ASANA_POLICY.md` — Authorized evidence-based task coordination and verified completion policy
- `.agents/roles/<role>.md` — Role-specific scope and handoff rules

Preserve technical contracts, existing work and evidence requirements. For execution and publication permission, apply the standing owner authorization above.

## Upstream integrity and evidence

Read `docs/architecture/UPSTREAM_INTEGRITY_POLICY.md` for architectural context. Prefer isolated Pinkha adapters, wrappers, protocols and packages, and preserve the canonical Hanlin engine. Make only source changes required by the requested task and record their exact provenance. The standing owner authorization above replaces older per-file and Git approval requirements. Successful compilation alone does not prove functional parity. Asana updates for the current wave are explicitly authorized and required.

## Apple builds on the dedicated Mac — 2026-11-24

Use the dedicated Scaleway Mac for Apple builds, simulator tests, archives and authorized TestFlight uploads. Read `build-runner-router` and `hybrid-workspace-bridge` for current connections. Source edits and canonical Git remain on Oracle; sync an exact reviewed SHA to Mac.

For validation controllers that require GitHub Actions identity, use the real repository runner labeled `pinkha-scaleway-mac` (`self-hosted`, `macOS`, `ARM64`). Do not fabricate CI run variables for a direct shell run. One owner schedules heavy Mac jobs and preserves reusable Products before checkout cleanup. Linux ARM64 native validation remains on the appropriate Linux runner. Reuse valid focused evidence, retain original failures, and report physical-device acceptance only after a real device run.


## Unified documents and original modular editors — 2026-12-01

Otzaria/Maktabah, Notebook and Pinkha/Anytype share one versioned document infrastructure. Editor selection and document storage are independent. Reuse the original Unified Documents SDK/store, NotesSyncKit, Hanlin MiniApps libraries and original editor implementations; do not create a parallel engine, imitation editor or copied host-specific SDK implementation.

- The shared SDK has one contract owner (PRO-02 for the current operation). Pin the exact package/schema version and dependency SHA; cross-project changes require an explicit recorded contract handoff. Notebook owns its original editor package/NotesSyncKit; Pinkha owns its original native editor/store; Otzaria owns its annotation/source adapters. PRO-03 owns coordinated integration and release for this operation.
- Preserve a stable logical document identity scoped to its authenticated account/workspace. Use original revision/CAS, durable acknowledgement, journal/outbox and consent rules. A preference change never migrates data, creates an independent unsynchronised copy, grants access or replaces a database.
- Original editors are injected providers over the same document/session. Report actual capabilities. Unsupported rich/opaque blocks, attributes, attachments, source metadata and relationships must survive edits byte-exactly where the original contract requires it. Never substitute a text preview for canonical rich content.
- Switching editors, windows or apps must retain the unsaved draft before retiring the previous owner; failure/cancellation must retain or restore it. Respect async drain/fencing and any uncertain original write. A fake UI or disabled dependency is not an implemented editor.
- Torah source links retain original stable backend/work/semantic identifiers, locator and text-selection provenance (including UTF-16 ranges and source version where available). Titles and URLs are display/transport, not source authority. Reopening must validate the original source and must not jump to unrelated content.
- Existing local/encrypted notes, IDs, history, CloudKit and Anytype links remain intact. Shared enrollment is explicit, gradual, idempotent and reversible. The managed storage experiment without E2EE stays on isolated experiment branches and data routes; production adoption and existing-data migration require the full acceptance and appropriate transition approval.
- Use one writer per worktree and one execution owner per shared check. Reuse accepted evidence only for matching code/dependencies/configuration/toolchain and tested behavior. Full-product acceptance requires the actual original built apps and real UI evidence; component tests or a detached SDK cannot establish three-app success. Keep unavailable physical-device gates open.
- Preserve each product's original design, Hebrew/RTL and LTR, accessibility, dark appearance, adaptive sizing and original supported platforms. SDK documentation must state installation/version, capabilities, lifecycle/storage contracts, migration and remaining platform gates.

Coordination master: https://app.asana.com/0/0/1221057340293893 . Shared handoffs: /mnt/development/projects/evidence/unified-documents-pro-20261201/ . Development source is on Google Cloud; Apple builds/signing use the existing Scaleway Mac. Preserve Development Archive and all other active work.
