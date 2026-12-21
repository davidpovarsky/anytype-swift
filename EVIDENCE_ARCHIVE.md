# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `agent/team-orchestration-20261018` |
| Parent commit | `4a3c85ba765d10ee98b95c1fd68a2648ec7cc8a7` |
| Files offloaded | 24 (303,185 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/agent__team-orchestration-20261018/evidence-delta.tar.zst` |
| Archive SHA256 | `fe60939a640f051ba606a52f84104961bdab26abec20d3f3f1b12059435ded22` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/agent__team-orchestration-20261018/MANIFEST.tsv` |

Restore any offloaded file: `git checkout 4a3c85ba765d10ee98b95c1fd68a2648ec7cc8a7 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
