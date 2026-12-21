# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Enforcement date | 2026-12-21 |
| Branch | `pinkha/torah-functional-ui-single-device-2026-10-18` |
| Parent commit | `1e1e1f1f3234774054b3dc9c5d6d6ee79308f857` |
| Files offloaded | 24 (312,299 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/pinkha__torah-functional-ui-single-device-2026-10-18/evidence-delta.tar.zst` |
| Archive SHA256 | `438532fd7205e3a7c48146f13ae03721bba8dc4c168aad2c52cfa9a339df6fc5` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261221/anytype-swift/pinkha__torah-functional-ui-single-device-2026-10-18/MANIFEST.tsv` |

Restore any offloaded file: `git checkout 1e1e1f1f3234774054b3dc9c5d6d6ee79308f857 -- <path>` (history is unchanged), or extract the archive.

Files referenced by code, scripts, CI workflows, Xcode/SPM/build manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project are kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/anytype-swift/<task>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` (on both `pull_request` and `push`) enforce this.

See [`CODE_ATLAS.md`](CODE_ATLAS.md) and `.github/code-atlas/current/` for the live repository catalog.
