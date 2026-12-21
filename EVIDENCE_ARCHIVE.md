# Evidence archive

This repository holds product code, tests and real documentation only.
Agent evidence, validation captures, QA run outputs and logs are stored outside the code repository.

| | |
|---|---|
| Offload date | 2026-12-15 |
| Branch | `codex/chatgpt-wave15-v5-shira-development-02-20261214` |
| Last commit that still contained the offloaded files | `6f0e9332838ef9a1cf7ef907c395b22b7ec4f341` |
| Files offloaded | 19964 (899,551,230 bytes) |
| Server archive | `/mnt/development/projects/agent-evidence/repo-offload-20261215/anytype-swift/codex__chatgpt-wave15-v5-shira-development-02-20261214/evidence.tar.zst` |
| Archive SHA256 | `26adf601219a5a58effc03ffa66a37cef0674ddc3b97796d8dbb0b12b394df05` |
| Manifest | `/mnt/development/projects/agent-evidence/repo-offload-20261215/anytype-swift/codex__chatgpt-wave15-v5-shira-development-02-20261214/MANIFEST.tsv` |

Restore a file: `git checkout 6f0e9332838ef9a1cf7ef907c395b22b7ec4f341 -- <path>` (history is unchanged), or extract the archive.

Files that are referenced by code, scripts, CI workflows, Xcode/SPM manifests or agent instructions,
team docs (`ai-team`), license/provenance files, top-level guides and every path that exists in the
upstream project were kept in place.

New evidence and logs: write them to `/mnt/development/projects/agent-evidence/<repo>/` or to the
untracked `.reports/` folder of your worktree, and reference them from Asana by path and SHA256.
`.gitignore` and `.github/workflows/evidence-hygiene-guard.yml` enforce this.

`CODE_ATLAS.md` maps describe their recorded reference versions; offloaded evidence paths listed there
are available at the commit above.

<!-- hygiene-guard-v2-20261221 -->
Guard upgraded on `2026-12-21`: `.github/workflows/evidence-hygiene-guard.yml` now enforces cleanliness on both `pull_request` and `push` (blocking new evidence/logs, `* (2).*` duplicates, and new top-level case collisions).
