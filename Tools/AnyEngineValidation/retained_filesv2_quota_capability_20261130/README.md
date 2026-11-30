# Retained FilesV2 quota capability — 30 November 2026

Current quota is **unknown**. The latest actual numeric result remains 28 November 2026, 17:49:48.30434928 UTC: storage limit **0**, usage **21,070 bytes**; shared-spaces limit **3**. The bounded known T2/HQ coordination windows contain no later provider grant or numeric quota success.

## Why no read-only observer is frozen

The retained observer starts native84a against the original Alice store. Its source and original receipt explicitly allow existing upload jobs to resume and operational store writes. The SDK starts the file queue before its Headless branch. In addition, a successful stale `Limits()` refresh calls `storeLimits` → `limitsKV.SetKV`, with `filesStore` bound as that KV. Thus even the existing GET route is not a zero-write operation.

The old local service exited normally and its process group was positively absent. Its historical port is not a current service capability. No old port, account, credential or provider endpoint was probed.

A narrower remote-read primitive exists in source: SDK internal `broker.Client.SpaceQuota` issues `SpaceInfo` through an initialized authenticated peer pool. It is not an already-qualified standalone command or public HTTP endpoint. Its transitive setup has not been proved read-only, and no new client or authentication path is invented here.

## Remaining gates

The original observation requires ROOT **2,281,701,376 bytes**, DEV **570,425,344 bytes**, and MEM **2 GiB** at admission; its live ROOT/DEV floors remain **2 GiB / 512 MiB**. The whole-qualified 01:50 observation fails both storage gates. It is dated evidence, not fresh admission. GNU and metadata floors do not replace these limits.

The user has authorized eventual bounded FilesV2 continuation. Root can coordinate that original startup path only with its actual store/queue side effects and freshly satisfied source, account, resource and process ownership gates. Alternatively, a genuine exact-account provider receipt can supply new evidence if the owner provides one through an existing authorized route. Neither path is presently asserted available by this review.

## Evidence and scope

`CAPABILITY_REVIEW.json` pins the exact original observer, plan, raw quota response, actual qualification and defining SDK/broker source ranges. `COORDINATION_INVENTORY.json` records the finite task/comment windows and selected exact original comments. The `retained/` files are archival originals, not an active source overlay or installation.

No host call, native/account startup, quota HTTP request, upload, retry, redemption, secret search, compiler or test was performed. Previous successful Files evidence and all historical failures remain unchanged. This does not diagnose the provider's zero grant, infer four-file cloud custody, or attribute the historical T2-L storage failure.
