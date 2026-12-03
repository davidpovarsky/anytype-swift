# Actual source structural offline peer acceptance

## Result

**PASS — one new real-P2P method:** `TestUnifiedManagedSourceStructuralOfflinePeers`.

The executed source is `701d5174a5774acb68abb0b6fef09d3f3de5de33`, whose only change over qualified native `088f1f67c064cd0218b6490150ad098628f802ce` is the new test file. No production source, authorization rule, runtime profile, qualification flag or original fixture method changed.

| Witness | Exact value |
| --- | --- |
| Actual native test input | `701d5174a5774acb68abb0b6fef09d3f3de5de33` |
| Input tree | `c1b971981ef5e69414b4dcb9d328890b35ce224b` |
| New test SHA-256 | `baae3b8516fbd130c6759d4a56339174bd2d8c99c75ecf18ef050a7f131d4c6e` |
| Actual execution | `peer-r3`, job `job_9c45581d2243` |
| Test / package time | 3.36 seconds / 3.458 seconds |
| Total command time including compilation | 68.971 seconds |
| Go exit code | 0 |
| Input receipt SHA-256 | `0fa3f95f4a45f9f8cf0bee05d68f365bffcba5151c5243db08508482619b67ad` |
| Complete native log SHA-256 | `e3b076a260a6f41692a1de8319b92d49c1524764fae58b85491d1b65fae1f287` |
| Completed | 2026-12-01T23:46:15.418141Z |

The native source and test remained byte-identical throughout the actual command. Earlier source, asset, encrypted, Store and HTTP cohorts were retained without selection or replay.

## Authentic scenario and assertions

The test reuses the existing `unifiedPeerDiscovery` and `unifiedPeerIdentity` from `unified_managed_peer_test.go`, the actual SDK/Space/database ownership pattern from `unified_managed_source_peer_test.go`, and the original public structural service/keyboard/group APIs already exercised by the source Store and HTTP fixtures. Discovery alone is injected. Actual signed changes travel through the original peer transport.

1. Peer A creates one source-v1 document with the original SourceKey, managed account/network/Space binding and native-derived logical/object/projection IDs. The fixture retains Hebrew, combining Unicode, an opaque workspace containing slash and NFC/NFD text, and nested unknown native style data.
2. The original activation service captures, prepares and commits a signed seed; the original epoch service prepares and commits its separate signed epoch. Peer B receives and independently verifies that same original source, seed, epoch and complete projection.
3. Both SDK owners are closed to remove established connections. The same two databases reopen with separate discovery domains and no local/network peer. Source identity and the complete shared structural view remain unchanged after each reopen.
4. Each disconnected peer captures and commits a different original keyboard Return operation against the same original block, projection and parent frontier. Each private original journal retains its exact first input and signed envelope. Both local reads initially report an applied-provisionally group, with no final/global ACK.
5. The actual databases reconnect through the original P2P transport. Both reach the exact two-group frontier and an equal full shared structural read. The original reducer reports one applied-provisionally group and one `conflict/precondition-changed` group.
6. Only the winning whole-group birth is active. Original block ID/order, all shared lineage/binding/outcome fields, the original block's complete canonical content, and all nested unknown style bytes remain exact. A losing birth is never published as an active block or semantic binding target.
7. Each peer reconciles and replays only its original private journal intention. Both signed envelopes remain authentic history, including the losing envelope. Neither replay adds a head or changes the conflict projection. Three settled head-sync/read rounds preserve the same view without echo.
8. The original source receipt still recovers its original signed change and fingerprint. Structural mode reports current source state unavailable with no current source reference. An equal-text generic write using a freshly read local sequence is refused by the native prepared-route fence. Same-peer legacy content and native version remain untouched.
9. Both SDK owners close. Only the receiving database reopens in its own discovery domain, with the other peer closed. Native source identity, full structural projection/frontier and original local journal receipt reconstruct from retained native storage.

Every field of `StructuralEditorRead` is compared across peers, including history/projection digests, native frontier, block order/IDs, canonical content bytes, lineage, bindings and outcomes. **Only `LocalAddSeq` and `LocalApplySeq` are excluded**, because they are explicitly local counters. No canonical field, native CID, unknown field, signature or comparison token is normalized away.

Cold reopen here is original native owner/database reconstruction within this Go test process. It does not claim OS-process termination, platform Keychain sharing, all-app integration, or Apple UI acceptance.

## Preserved setup failures

These failures are retained as separate evidence and are not mislabeled as native test failures or successes.

| Attempt | Actual outcome |
| --- | --- |
| peer-r1 / job_e63d29d809a7 | Controller failed while collecting input receipts: it referenced absent `any/go.work`. No Go command, compiler or test ran. Exact exception and terminal receipt retained. |
| peer-r2 / job_bac1b6de1f2e | Go exited 1 in 0.042 seconds before compilation because the sparse checkout omitted original `sync` and `heart` workspace modules. The original root `go.work` was already unchanged. Exact command/input/log/result retained. |
| peer-r3 / job_9c45581d2243 | The original tracked `sync` and `heart` modules were materialized from the same source pin, matching the qualified HTTP checkout. All four module manifests matched Git. Original `go.work`, production and test source stayed unchanged. The single native test then compiled and passed. |

The correction materialized original tracked source only. It did not alter module bindings, substitute engines, change permissions or relax any acceptance assertion. The two durable runner files are retained under `controllers/`.

## Qualification boundaries and custody

This receipt closes the bounded **source-v1 shared-seed/epoch structural offline conflict and reconnect scenario**. It does not establish final consensus, a remote ACK, arbitrary future history capacity, every possible edit combination, or product rollout. Historical `NativeRecordObserved` remains distinct from the separately verified current projection.

The immutable 088 source freeze and its false/pending product flags are not rewritten. The new peer receipt can be included in a later coherent candidate source qualification with its exact scope and actual input pin. `runtimeQualified` and `keyboardActivated` remain false; no Apple producer or product profile was changed by this task. The root owner separately coordinates the pending native style DTO/renderer boundary before any new producer.

Google evidence is retained at:

`/mnt/development/projects/evidence/pro02-source-structural-peer-20261201/`

All selected input/result/log and setup failure files are copied byte-exact here; `evidence.json` records their hashes. Source and evidence publication is handled by the root owner. Encrypted Development Archive custody remains pending under the existing query-quota403 condition; no upload retry, alternate destination or local retirement occurred for this gate.
