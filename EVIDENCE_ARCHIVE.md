# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `develop` |
| Parent commit | `81293d257e3380eb403f0b3c89783fdc430c0b99` |
| Files offloaded | 24 (544,549 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/develop/evidence-delta.tar.zst` |
| Archive SHA256 | `1627c0a0e32bcd4e6816869c2a71a2c4db23eda43fead4764ac5b8f7f1a0f01f` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/develop/MANIFEST.tsv` |

Restore any offloaded file: `git checkout 81293d257e3380eb403f0b3c89783fdc430c0b99 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.

<!-- hygiene-guard-v2-20261221 -->
Guard upgraded on `2026-12-21`: `.github/workflows/evidence-hygiene-guard.yml` now enforces cleanliness on both `pull_request` and `push` (blocking new evidence/logs, `* (2).*` duplicates, and new top-level case collisions).
