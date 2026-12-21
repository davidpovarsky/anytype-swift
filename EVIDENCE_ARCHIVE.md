# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `sync/gcp-preserve-20261221/otz-sdk03-single-mac-1219` |
| Parent commit | `7d2ac27cfccad77b4cb312edfda757cdc9f2f48d` |
| Files offloaded | 5610 (177,855,375 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/sync__gcp-preserve-20261221__otz-sdk03-single-mac-1219/evidence-delta.tar.zst` |
| Archive SHA256 | `5b2a0312939959a1b38d3115dc4850caad3d5cf8fb3045bae55e5f116dace2c2` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/sync__gcp-preserve-20261221__otz-sdk03-single-mac-1219/MANIFEST.tsv` |

Restore any offloaded file: `git checkout 7d2ac27cfccad77b4cb312edfda757cdc9f2f48d -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
