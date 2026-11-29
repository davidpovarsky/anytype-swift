# Download-cache storage observations — 2026-11-29

This additive carrier preserves two distinct bounded read-only observations and the earlier incomplete observation used as source provenance. It qualifies no cleanup candidate. Global download-cache archive allocation remains **UNKNOWN**.

## Actual outcomes

| Observation | Actual outcome | What the evidence establishes |
| --- | --- | --- |
| N: one fixed download-root walk | Exit 1 in 0.23 seconds; incomplete at the unchanged 128-bucket bound | 129 entries examined, 128 directory inodes accounted, 532,480 bytes of partial directory allocation; no ordinary file reached |
| Root: twelve fixed protocol ZIP paths and one optional toolchain directory | Exit 0 in 0.11 seconds | All twelve named ZIP leaves were absent; the optional toolchain directory component was absent at the recorded time |

The empty large-file list in the incomplete walk is not an empty-cache finding. Its 532,480-byte partial allocation is directory metadata, not archive data or a reclaimable amount. The twelve-path observation does not establish whether other archives exist.

## Fixed scope and original evidence

N's walk was limited to `/root/go/pkg/mod/cache/download`. It retained the donor's 20-second wall, 18-second scan, two-second final reserve, 100,000-entry, 128 MiB address-space, 32-FD, depth-20 and 128-bucket bounds. Exactly three literal changes altered the fixed scope and labels. The complete forward/inverse proof and both whole sources are retained.

The original full tool response, exact text member, exact compressed wire frame, and whole decoded JSON are retained byte-for-byte. The decoded JSON was reconstructed locally from already received bytes under a bounded gzip decoder; that operation made no additional Oracle call. Raw metadata tokens were not regenerated through floating-point JSON serialization.

Root's separate fixed-path source, original response and exact stdout are also retained. The retained qualification joins the original zero exit to the exact stdout and all twelve absent rows. It does not promote the earlier incomplete result.

The earlier three-root incomplete result is preserved under `basis/` as historical provenance. That observation accounted only four rows under `/root/go`; it did not descend the module download cache. It is not a source of current archive or ownership conclusions.

## Effects and limits

Both new observations read metadata only. They opened no file payload, read no xattrs, followed no symlink target, launched no child and created no host output. This publication performs Git evidence operations only. No observation was retried.

All `.mod`, `.info`, `.ziphash`, extracted module sources, toolchains, accounts, active inputs and earlier evidence remain protected. There was no archive transfer, deletion, cache mutation, source execution or compiler/test run. Consumer ownership, duplicate-byte retention and safe retirement are unqualified. Native, Swift, Files and component resource gates remain unchanged.

## Normal publication

This directory is a new isolated evidence prefix on the N-owned branch `codex/chatgpt-wave15-w1-storage-seven-observations-20261129`, extending commit `10ac9824f6a7aebcb396a0780c0016dafc104e10`. The prior `fixed_storage7_observations_20261129` carrier and every other parent-tree entry are preserved. The ordinary publication receipt records complete blob readbacks, the source and receipt parent relationships, full tree inverses and the final non-force ref update.

The source and evidence commits make these observations durable. They do not authorize another observation or any host action.
