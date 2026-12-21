# Anytype iOS App

Privacy-focused, local-first workspace for iOS. Swift + SwiftUI + Custom Middleware (Protobuf).

## ⚠️ CRITICAL RULES - NEVER VIOLATE
1. **NEVER commit/stage without explicit user request**
2. **NEVER add AI signatures in code**
3. **NEVER run destructive git operations** without explicit approval
4. **Always present action plan** before implementing multi-step changes

## 🚀 Quick Start
```bash
make setup-env && make setup-middle  # First time
make generate                                             # After any asset/flag/localization change
```
**Requirements**: Xcode 16.1+, Swift Package Manager
**Compilation**: Report changes to user — they verify in Xcode (faster with caches).

## 📚 Knowledge Map

This file is a **table of contents**, not an encyclopedia. Deeper docs live in-repo.

### Architecture & Patterns
| Topic | Location |
|-------|----------|
| MVVM, Coordinator, DI, code style | `Anytype/Sources/IOS_DEVELOPMENT_GUIDE.md` |
| Taste invariants (mechanical rules) | `TASTE_INVARIANTS.md` |

### Design System
| Topic | Location |
|-------|----------|
| Colors, typography, icons, spacing | `Anytype/Sources/PresentationLayer/Common/DESIGN_SYSTEM_MAPPING.md` |
| Typography reference | `Anytype/Sources/PresentationLayer/Common/TYPOGRAPHY_MAPPING.md` |

### Localization
| Topic | Location |
|-------|----------|
| Full guide | `Anytype/Sources/PresentationLayer/Common/LOCALIZATION_GUIDE.md` |
| Quick search | `rg "term" Modules/Loc/Sources/Loc/Generated/Strings.swift` |

### Code Generation
| Topic | Location |
|-------|----------|
| Feature flags, SwiftGen, Sourcery | `Modules/AnytypeCore/CODE_GENERATION_GUIDE.md` |
| Feature flags source | `Modules/AnytypeCore/.../FeatureDescription+Flags.swift` |

### Code Review & Quality
| Topic | Location |
|-------|----------|
| Review guidelines | `.claude/CODE_REVIEW_GUIDE.md` |
| Self-review checklist | `.claude/skills/self-review/SKILL.md` |
| CI workflows | `.github/WORKFLOWS_REFERENCE.md` |

### Skills (Auto-Activate)

| Skill | Triggers On |
|-------|-------------|
| `ios-dev-guidelines` | `.swift` files, architecture |
| `localization-developer` | Localization work |
| `design-system-developer` | UI/design work |
| `code-generation-developer` | Code generation |
| `code-review-developer` | PR reviews |
| `self-review` | Post-implementation quality check |
| `confidence-check` | Implementation tasks |
| `linear-developer` | Linear issues/CLI |
| `ios-simulator-skill` | Simulator/build/test |
| `swift-concurrency-developer` | Concurrency/actors |
| `swiftui-patterns-developer` | View structure |
| `swiftui-performance-developer` | Performance issues |
| `liquid-glass-developer` | iOS 26 glass effects |
| `analytics-developer` | Analytics events |
| `feature-toggle-developer` | Feature flags |
| `tests-developer` | Unit tests, mocks |
| `apple-docs-developer` | Apple API lookup |
| `decompose` | Task breakdown, subtasks |

## 🔒 Pre-Implementation Gate
When `confidence-check` activates, run 5-check assessment before writing code:
```
[ ] No duplicates found (25%)    [ ] Follows MVVM/Coordinator/DI (25%)
[ ] Verified existing code (20%) [ ] Uses Loc/Color/Image system (15%)
[ ] Root cause understood (15%)  → PROCEED ≥90% | PAUSE 70-89% | STOP <70%
```

## 🏗️ Project Structure
```
Anytype/Sources/
├── ApplicationLayer/    # App lifecycle, coordinators
├── PresentationLayer/   # UI components, ViewModels
├── ServiceLayer/        # Business logic, data services
└── Models/              # Data models, entities
Modules/                 # Swift packages (AnytypeCore, Loc, Assets, Services)
```

## 🔄 Git Workflow

### Task-Based Branching
**First thing when starting any task**:
1. Fetch Linear issue: `linctl issue get IOS-XXXX --json`
2. Extract `gitBranchName` field: `| jq -r '.gitBranchName'`
3. Switch immediately: `git checkout <branch-name>`

**linctl reference**: `.claude/skills/linear-developer/SKILL.md` | https://github.com/dorkitude/linctl

### Branches & PRs
- **Main branch**: `develop`
- **Feature branches**: `ios-XXXX-description`
- **Commit messages**: Single line
- **Commit tone**: Direct, technical, no buzzwords. Focus on what changed and why.
- **PR format**: `## Summary` + 1-3 bullet points (no test plan needed)
- **Release branches**: Target release branch in PR, add "Release" label

### GitHub CLI
```bash
gh pr view <PR_NUMBER> --repo anyproto/anytype-swift
gh pr diff <PR_NUMBER> --repo anyproto/anytype-swift
```

**Workflows documentation**: `.github/WORKFLOWS_REFERENCE.md`

### Linear Integration
- Extract task ID from user request or branch name
- Use `gh` tool for related PRs
- Update progress with Linear MCP tools

## 📋 Tips
- For trivial visual/cosmetic PRs only (color changes, spacing tweaks, copy updates), add label "🧠 No brainer". Never use for logic, caching, data flow, or bug fixes.
- Use `rg` for searching large files
- Feature flags for all new features
- `Loc` is pre-imported; import `AnytypeCore` for feature flags
- When stuck after 2-3 attempts, step back and try a different approach

## ⚠️ Common Mistakes
- **Autonomous Committing**: NEVER commit unless user explicitly asks
- **Wildcard Deletion**: Always `ls` first, delete individually
- **Incomplete Mock Updates**: `rg "oldName" --type swift` → update ALL references
- **Over-Engineering**: Three similar lines > premature abstraction
- **Guessing Before Reading**: Always read the file before suggesting changes

## 💡 Quick Reference
- `Loc` is pre-imported; import `AnytypeCore` for feature flags
- Icons: `Image(asset: .X32.qrCode)`, `Image(asset: .X24.search)`
- Colors: `Color.Text.primary`, `Color.Shape.transparentSecondary`
- When stuck after 2-3 attempts, step back and try a different approach

## Living Project Board

`PROJECT_BOARD.md` is this repository's shared living project board. Before starting substantial work, scan it for relevant context. During normal work, agents should proactively add concise, actionable entries when they discover something with genuine future value, including:

- useful technical discoveries
- optimization opportunities
- implementation tricks
- architectural ideas
- possible future improvements
- experiments worth running
- unresolved issues or questions
- follow-up work that should not be lost

Do this proactively even when the discovery is incidental to the current task. Do not add trivial observations, temporary debugging chatter, information already documented elsewhere, generic suggestions with no project relevance, or every step performed during a task. The board supports memory but is not a source of truth when repository code, documentation, or current state contradicts it.

When an item is implemented, mark it complete and optionally record the date and commit/PR, moving it to `Done` when useful. Delete or archive obsolete entries when appropriate.

Updating `PROJECT_BOARD.md` as a side effect of another task is allowed and encouraged when a worthwhile discovery is made. Recording an idea is allowed; implementing unrelated ideas is not.

Preserve all existing repository-specific instructions.

## Mandatory clean-upstream and owner approval gate (2026-10-22)

Read `docs/architecture/UPSTREAM_INTEGRITY_POLICY.md` before implementation, integration or QA. Original Anytype upstream/develop, Heart, protobuf and generated code are read-only for Pinkha custom work unless the owner explicitly approves a specific file/hunk; legacy modifications are not authorization. Prefer isolated Pinkha adapters, wrappers, protocols and packages. Do not claim successful compilation proves functional parity. Asana is read-only unless the user explicitly asks to update/sync. Preserve all stricter original Anytype rules, including CLAUDE.md: no staging/committing without explicit user request.

<!-- itorah-hygiene-and-catalog-policy-20261221 -->
## Repository Cleanliness, Order & Cataloging Rules (Mandatory)

1. **Product Code, Tests & Real Docs Only (`EVIDENCE_ARCHIVE.md`):**
   - Never commit agent evidence, validation captures, QA run outputs, screenshots/videos, or logs into this repository (`evidence/`, `Evidence/`, `Verification/`, `artifacts/`, `reports/`, `docs/**/validation/`, `Documentation/Validation/`, `Documentation/QA/`, `*.log`, `*.stdout`, `*.stderr`, `*.ips`, `*.xcresult/` outside `Tests/`/`Fixtures/`/`testdata/`).
   - Store all evidence outside Git under `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or untracked `.reports/`, and cite exact path + `SHA-256` in Asana.
2. **Branch & Structural Order:**
   - Always branch from an up-to-date, cleaned branch that already contains `EVIDENCE_ARCHIVE.md`, `CODE_ATLAS.md`, and `.github/workflows/evidence-hygiene-guard.yml`. Never branch from stale pre-cleanup commits.
   - Never commit duplicate root files (`* (2).*` such as `CLAUDE (2).md`), stray root logs/archives, or new top-level case-sensitivity collisions (`Docs/` vs `docs/`, `Scripts/` vs `scripts/`, `Tools/` vs `tools/`).
   - Keep local worktrees minimal and clean up temporary worktrees after pushing.
3. **Code Cataloging (`CODE_ATLAS.md` & `.github/code-atlas/current/`):**
   - Consult [`CODE_ATLAS.md`](CODE_ATLAS.md) and the live branch catalog ([`MODULES.md`](.github/code-atlas/current/MODULES.md) · [`TREE.txt`](.github/code-atlas/current/TREE.txt) · [`paths.tsv`](.github/code-atlas/current/paths.tsv) · [`symbols.tsv`](.github/code-atlas/current/symbols.tsv)) BEFORE broad searches or structural edits to respect module ownership and Upstream/Downstream boundaries.
   - Refresh the catalog when adding major modules, targets, or long-lived branches (`/mnt/development/tooling/bin/enforce_repo_hygiene_atlas.py`).
4. **Automated Enforcement:**
   - `.gitignore` and [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml) (running on both `pull_request` and `push`) enforce these rules. Never delete, weaken, or bypass them.
5. **Continuous Sync, Merge & Zero-Loss Rules:**
   - Commit and push scoped work to `origin` at every milestone and before ending any session or handoff; never leave unique code stranded only in local worktrees or `/tmp`.
   - Before starting work and before opening/updating a PR, run `git fetch origin` and merge the active canonical integration base (`git merge --no-edit origin/<base>`) so branches never drift.
   - Never delete a worktree unless `git status --porcelain` is clean AND exact `HEAD` SHA is verified on GitHub (otherwise preserve to `sync/<host>-preserve-<date>/<slug>`). Never force-push shared branches; merges to `main`/release and signing require explicit owner approval.
<!-- /itorah-hygiene-and-catalog-policy-20261221 -->
