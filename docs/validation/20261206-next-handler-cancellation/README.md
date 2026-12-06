# Original HandlerStorage — native seven-case acceptance

The isolated candidate **d96af73e7a47502f14721b90587f5a87bd064f69** passed all **7 methods, 0 failures, 0 skips** at **2026-12-06 07:59:40 UTC** in the full original AnytypeCore package on Mac Catalyst. The same corrected seven-method fixture failed one observable-state assertion on the unchanged original product. No existing service, SDK, Journal or engine producer was replaced.

## Product behavior

The public HandlerStorage actor, original ordered registration array, actual Combine AnyCancellable and synchronous cancellation stay unchanged. Only the private CancellableHandler cell now synchronizes its optional state with NSLock. A getter retains its snapshot while locked; cancellation retains the removed handler, clears the cell, unlocks and then releases captured user state. Destruction can re-enter the original storage without observing the already-retired registration or running under the cell lock.

Original upstream provenance: anyproto/anytype-swift develop 7f4faf14b1d14274564a182c223d408527ce028f; original blob acb2a5aed1317029d3d734a79a468715575be52c. Original NotificationsSubscriptionService and ProcessSubscriptionService consumers are byte-identical and uncompiled in this focused gate.

## Actual evidence, including failures

| Phase | Source | Actual result |
| --- | --- | --- |
| R1 | 59a2e5479dc87c33cb21603f97e3993c1769d559 | Fixture compiler exit65, zero tests. Swift rejected synchronous semaphore waits in two async Task bodies. |
| R2 | 10dde84ad4bfdbc19b92c2cd14c4a0cb2d38480a | Native 6 PASS / 1 FAIL. During captured-state destruction via original CancellableHandler.cancel and native Combine cancellation, reentry observed snapshotCount1, expected0. |
| R3 | d96af73e7a47502f14721b90587f5a87bd064f69 | Native 7 PASS / 0 FAIL / 0 SKIP, identical corrected fixtures and dependencies, sole measured product change is HandlerStorage.swift. |

The fixture correction uses a test-only actor continuation gate for the two Swift Tasks. Synchronous Dispatch workers keep their original bounded semaphore gates. All seven scenarios and29 assertion calls remain. Corrected R2 and R3 fixture SHA256 is f5e209d9636cabb13f6326a0fb2ce4d3a9b219b7d04061e743b47c8738158bf9; the two changed async coordination bodies are not misreported as byte-identical to the initial R1 source.

ThreadSanitizer was enabled and its real compiler flag/native runtime were observed. **No ThreadSanitizer data-race diagnostic was emitted.** The baseline failure is an actual observable-state error during capture destruction. Three Thread Performance Checker QoS warnings were retained in both native rounds. No checker/assertion was disabled or weakened.

## Native source and custody

The full original local AnytypeCore, Logger and AppTarget graph uses the unchanged manifests and exact three original host-lock revisions: Pulse c102aaa266ac69a26d08ee6861da710283988e3b, swift-log96a2f8a0fa41e9e09af4585e2724c4e825410b91, SwiftProtobuf c6fe6442e6a64250495669325044052e113e990c. All70 input hashes and658 dependency source files were stable. Relative to R2, only the private-cell product file changed. The generated Core consumer lock is recorded separately and mapped to the original host pins.

R3 packet: /Users/m1/builds/pinkha-next-255b921a/handler-cancellation-evidence/original-handler-cancellation-candidate7-r3-native-pass.tar.gz

137320962 bytes; SHA256 975d86cfca83aaca96009a1a98d99fd6d89bc27d0960c380b822c7534fec6297; 2403 members; internal manifest.json. Exact executed binary, source70, dependency658, native logs and full xcresult are included. Every packet member was verified. Resolver2775/native4357 and their groups were absent and the owned lease finished before sealing. No cache reuse preceded custody.

R2 full runtime packet and R1 compile-failure packet remain immutable; see baseline7-r2-packet.json, baseline7-r2-failure-observation.json and FIXTURE_ASYNC_GATE.md. Archive mtime stores integer seconds while the manifest preserves original fractional mtime; symlink target strings remain exact. This metadata representation is not content drift.

This gate qualifies the original Core behavior exercised by these tests. Services integration, full App and iPhone/iPad behavior remain **NOT_RUN**. There is no claim of universal race freedom or whole-product acceptance.

Owner: conv-255b921ab603498188a57fe1ea49dfdb / agent-3f0aa566e5f5467cb3a39b8f30884658; Asana1221198397045000.
