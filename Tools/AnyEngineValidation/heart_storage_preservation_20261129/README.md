# Heart storage preservation: fail-closed source overlay

This delivery stops storage creation/opening when inspecting or preserving a possible orphan WAL fails. It also stops two later recovery paths from returning “missing storage” when their backup rename failed.

**Status: source reviewed; all 17 focused real-package test events are NOT_RUN.** Root’s independent source and fixture peer is retained verbatim in `peer/root-source-peer.json`. No retained account, native Account.Select call, Go compiler or test ran as part of this delivery.

## Exact change

`OVERLAY.json` is the two-path composition contract. The existing `space/spacecore/storage/anystorage/storageservice.go` must match the exact e68121d8a277364314d882fe87c901c9fece473c preimage. Replace it with 0423d4b45be09ef98bdee276da2c22312dba1b82; add the absent `space/spacecore/storage/anystorage/storageservice_orphan_wal_failure_test.go` from 66c28b7333eefe91575bbd1f35a7d3bda76922a2. Preserve W3’s latest generated/proto and all other source joins.

The helper now returns both a preservation decision and an error. Both original callers return on error before `anystore.Open`. A missing or empty main database triggers WAL inspection; a nonempty WAL must be backed up successfully before creation can proceed. A healthy nonempty main and a genuinely empty/missing store retain their prior behavior. Later corruption/uninitialized-storage backup failures propagate the actual rename error rather than authorizing missing-storage fallback.

Successful backup, snapshot revocation, space locks, context/version safeguards and the remaining 21 complete production functions stay byte-exact. The seven-rule whole-source inverse and the complete package callsite census are included.

## Real regression scope

The exact selection is five parents plus twelve children. Four new parents exercise both pre-open callers, real inspection errors, the two later recovery branches, and missing-main/WAL-only success and failure. The unchanged `TestOrphanWal` adds its three existing positive cases.

The fixtures use only fresh `t.TempDir` trees and actual production service/SQLite APIs. A synthetic “.” space ID forces an actual self-descendant rename failure even when the process runs as root; no fake rename or permission assumption is used. The pre-open cases assert the original bytes, inode, mode and modification time remain exact and no replacement database appears. A valid uninitialized database case honestly allows normal open/close bookkeeping while requiring its original identity, real reopenability and missing collections.

`REAL-PACKAGE-RECIPE.json` retains default vet, CGO_ENABLED=1 and a 60-second test timeout. Its dependency/tool/Cgo/resource prerequisites remain open. This Heart module uses any-store v1.0.3 and v2.4.3; SDK/journal acceptance is not transferred.

## Custody and preserved history

The complete d43 donor map and all seven original package bodies are retained. Actual fixed source reads preserve raw tool envelopes, exact stdout frames, complete decoded bytes and full11 identity checks. The final 706-byte snapshot-owner body came from W3’s exact custody path; it adds no preservation-helper callsite.

Earlier drafts, the original 13-event recipe, the missing-main finding’s predecessor and metadata precision records remain immutable. The initial function-boundary record covered only the `chan struct{}` signature for one unchanged function; the final proof records its complete 252-byte body and rechecks all 25 functions. No code changed for that proof correction.

This source finding is not an attribution of the historical T2-L failure or a claim of observed user-data loss. The current source carrier is separate from runtime acceptance. All active W3 source maps and integration branches remain untouched.

## Publication

Isolated branch: `codex/chatgpt-wave15-w1-heart-storage-preservation-20261129`  
Sole source parent: `333f85563a624bdf6dcd449a41a1e4b78c7b2fe1`  
Fresh prefix: `Tools/AnyEngineValidation/heart_storage_preservation_20261129`

The evidence child records whole blob joins, both complete additive tree inverses, sole parents and leased non-force ref updates.
