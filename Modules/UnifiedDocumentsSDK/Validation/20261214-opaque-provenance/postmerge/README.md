# Post-merge validation

Integrated commit: `d9a999c981df2b22d5fdc8ef9738adb4eaba1517`.
The five package modules match the tested `c9ccf692` candidate exactly in Git.
All 824 tracked files in those modules were materialized/verified against the
integrated Git tree on Mac1. Only documentation and new evidence needed staging;
the original compiler cache was reused.

The seven selected methods executed again after integration, exit 0, zero
failures, no timeout, 69.193 seconds. Exact commands, times, source/test hashes,
unchanged original lock, seven unique method names and process closure are in
the adjacent raw receipts. Both the source and process group were verified after
completion at 2026-12-14 16:58:26 UTC.

Full closed evidence: 49,377 bytes,
SHA-256 `c27a196f45aea73b41e9df34be42a436ea15ba4da379288d801d62ff90a69fc2`,
retained on Mac1 and GCP at
`/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/ud-postmerge-provenance-evidence.tar.gz`.
The full integrated-source manifest is inside that archive, SHA-256
`0803ea9db5d92765c5273bc04c9c084801cdb609b679772bc557790e87ecd2ff`.

The earlier evidence archive upload was refused by Google Drive's shared-project
requests-per-minute quota (HTTP 403); no encrypted upload or fresh restore is
claimed for that failed attempt. Local evidence and committed raw receipts are
retained, with no source/cache deletion or credential changes.
