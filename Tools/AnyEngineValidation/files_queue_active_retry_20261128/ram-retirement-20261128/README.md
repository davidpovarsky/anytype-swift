# Closed queue RAM retirement

**Actual PASS:** `job_ed224a7e5396`, 2026-11-28 17:04:39.749486–17:05:10.463760 UTC, 30.71 seconds. The exact reviewed controller retired 5,748 files and 842 directories, releasing **498,147,328 allocated bytes** from four closed queue RAM targets. There were no children, signals, errors, pending effects or automatic retries.

| Exact RAM target under /run/pinkha-w1-files-queue-component-20261128-attempt1 | Outcome | Original allocated bytes |
| --- | --- | ---: |
| cache-upper/baseline | Retired | 161,337,344 |
| cache-work/baseline | Retired | 0 |
| cache-work/candidate | Retired | 0 |
| work | Retired | 336,809,984 |
| cache-upper/candidate | Preserved unchanged | 161,349,632 |

The retained candidate upper, all 42 queue ROOT evidence files and 11 directories, the separately retained source-input manifest, and the six generated test-main/importcfg proof-copy joins were protected. Both fresh current-use/mount censuses were complete and empty; the ordinary parent mount namespace stayed unchanged. The complete survivor manifest equals the original candidate manifest. These are the controller's actual qualified result and readback findings, not future cache-use admission.

## Preserved failure and exact observed baseline

The first attempt `job_861a34666f79` failed before owned output or any retirement. Its protected ROOT identity assertion correctly refused later atime changes. The exact diagnostic independently read all 41 original files: all bytes, hashes and non-atime identity fields matched; exactly 17 atimes differed. No reader attribution or timestamp restoration is claimed.

The successor embeds both original raw snapshots and the failed stdout, proves those precise transitions using lossless decimal integers, then strictly checks every field of the current identities again. Its eight-edit inverse recovers the preserved first source byte-for-byte. Targets, deletion loops, per-leaf journals, survivor audit and resource limits did not change. Both Root and E source peers and the single syntax-only observation are included.

## Actual evidence and retention

`actual/receipt.json` is deliberately provisional: its status remains `RETIREMENT_RECEIPT_CANDIDATE_REQUIRES_EXACT_QUALIFIED_STDOUT`. Acceptance joins that exact receipt to `actual/qualified-stdout.json`, which reports `terminalReceiptQualified=true`, all four effects complete, unchanged protected evidence and empty errors.

The whole 5,420,896-byte journal is retained at the original ROOT output path. A separate read-only, no-follow, no-atime streaming read verified all bytes, SHA-256, 13,180 lines and every identity field. `RETAINED_OUTPUTS.json` lists the complete journal, full original manifest, full survivor manifest and all other output files with exact physical locators and hashes. Those large unique files remain intact; this evidence carrier publishes their exact provenance and full-stream verification rather than claiming their payloads are copied into Git.

The post-receipt observation at the end of this run was ROOT **1,744,076,800 B**, DEV **3,202,519,040 B**, RAM **1,058,459,648 B** and MemAvailable **4,095,774,720 B**. These are timestamped run observations, not a current capacity query. ROOT was still **537,624,576 B** below the unchanged 2,281,701,376-byte native admission floor.

## Acceptance boundary

The earlier queue baseline negative control and ten candidate component passes remain unchanged. This action did not compile, run tests, invoke the native engine, open an account, query cloud quota, delete account data, alter source maps or lower any guard. Fresh cloud quota remains unknown and the retained quota observer remains held under its original gates.

A future isolated build may separately propose the retained candidate upper as the first read-only lower over the original warm lower. The upper alone is not a complete cache. `WARM_CACHE_BOUNDARY.json` records the exact composition and remaining admission requirements; no mount or reuse is authorized by this retirement receipt.
