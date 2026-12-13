# SQC ab7 source against the selected combined native library

Date: 2026-12-13. Source review only; no native, compiler or release result.

## Comparison and result

The applicable comparison is App `c821f0c60a640cb2f6e8771919edcc700461caa9` to the proposed merged tree `60fef6ad66da9711ed005676227abd83c838e620`, which incorporates SQC `ab7b3e69e00ce8595e4287d3a8d09ce0b000a839`. It changes 33 files. Comparing the standalone SQC branch with c821 would also show current App changes that the real merge preserves; that is not the integration delta.

The merged generated source adds an unconditional reference to `Lib.ServiceAccountGlobalP2PSet` in `Modules/ProtobufMessages/Sources/Generated/service+invocation.swift`, with a corresponding generated invocation adoption. The selected combined 49d artifact's `Service.objc.h` (152,895 bytes, SHA256 `c26fcf9a7e866352ac950934f32c0a9669dea9d69072a135f1b5e2e1aaa80bc6`) does not expose this symbol. A separate read of the original native source commit `75d80ae8e6246b8313dbf5f10270a7a621618efe` finds no `GlobalP2PSet` export in `heart/clientlibrary/service` either.

Consequently the generated invocation is not compatible with the currently selected native interface. The `Libraryfile` version change to `v0.51.15-nightly.20261211.1` does not change this result: the unchanged `Modules/ProtobufMessages/Package.swift`, under `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-v1`, still selects `Dependencies/Middleware/Lib.xcframework`. The previous Libraryfile label is not a substitute for its actual 49d source and header provenance.

## Additional functional changes

The new protocol includes Account Create/Select global-P2P preference field 12, the GlobalP2PSet command and preference enum, P2P status local-discovery and iroh peer ID fields 4 and 5, History Version integration name field 7, Account Auth AppInfo last-used field 10, and ChatMessage integration name field 19. Unknown-field tolerance in an older protobuf implementation does not establish that it performs these new operations or emits the new status information.

The merged proposal also changes TorahInspector from the accepted fc4 revision to dca6d251 and streaming-markdown from 3ab to 20a6794, with associated package locks and module updates. Existing component acceptance is not automatically evidence for those new dependency inputs.

## Required integration input

A new original combined native artifact must expose the new Heart API while preserving the Any embedded runtime, the existing custom gomobile bridges and the two selected Apple slices. Its complete source manifest, generated headers, binary digests, original producer receipt and runtime identity must agree. A plain Heart nightly artifact cannot silently replace the combined library. The new iOS discovery bridge will also require its own original exported interface and corresponding artifact if that implementation adds a gomobile symbol.

After the matching artifact and App identity/pins are available, compile and native acceptance must verify the GlobalP2P preference and callbacks, both engine lifetimes, and actual local discovery/synchronization. The current multicast permission gate, Global P2P functionality and original acceptance remain in force. No App source, live artifact, profile or entitlement was changed by this review.

The exact binary-to-source map and the complete 5,133-file source readback are in this directory's README and JSON receipts. Root's original proposed merge patch is retained at `root-sqc-ab7-integration/candidate.patch`, SHA256 `b0982b8f01f9595d795e573a783386bd8d42e02adf6ded393b4567a4a4f189ec`.
