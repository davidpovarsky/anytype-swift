# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `codex/chatgpt-wave15-shared-20261121` |
| Parent commit | `19156d1b2ca1fd26437c56ea24bef050f219cdf3` |
| Files offloaded | 6970 (264,064,291 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/codex__chatgpt-wave15-shared-20261121/evidence-delta.tar.zst` |
| Archive SHA256 | `4d7374a459841aea6031c581f30362decd8aed09dda741e1131d041b9afdf96a` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/codex__chatgpt-wave15-shared-20261121/MANIFEST.tsv` |

Restore any offloaded file: `git checkout 19156d1b2ca1fd26437c56ea24bef050f219cdf3 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
