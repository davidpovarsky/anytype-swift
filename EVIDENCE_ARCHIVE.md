# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `pinkha/testflight-r107-20261211` |
| Parent commit | `ab887946296f3e9e19e10dd1f073a7f7d5a51da7` |
| Files offloaded | 19595 (885,226,926 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/pinkha__testflight-r107-20261211/deduplicated-in-repo-blob-index-and-git-parent` |
| Archive SHA256 | `-` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/pinkha__testflight-r107-20261211/MANIFEST.tsv` |

Restore any offloaded file: `git checkout ab887946296f3e9e19e10dd1f073a7f7d5a51da7 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
