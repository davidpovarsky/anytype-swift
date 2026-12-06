# Original file-download handoff preservation

## Source and ownership

This is a narrow continuation of the original Anytype download flow, not a second downloader or storage engine. The original source at upstream develop `7f4faf14b1d14274564a182c223d408527ce028f` was compared byte for byte with qualified Pinkha `6edc529679eb67ddde5b9621d1571bd669e36bac`. The original FileDownloader, FileDownloadingViewModel and FileDownloadingModuleOutput all match. The task is Asana `1221197429342376`, conversation `conv-255b921ab603498188a57fe1ea49dfdb`, real worker `agent-3f0aa566e5f5467cb3a39b8f30884658`.

The original completion method deleted the global temporary path plus the server's suggested filename before moving a new download there. An earlier document-picker handoff or an independently owned file could therefore be replaced. Without a suggested filename the computed destination was the temporary root itself. **The missing-name original path has not been executed.** The original baseline fixtures use only unique, explicitly owned UUID filenames.

This cannot be repaired solely in a downstream output observer: the original method deletes the existing path before invoking that observer. Under the standing project authorization, the smallest original hook replaces that completion method's deletion/move block with a helper on the original FileDownloader. Original session creation, delegates, downloadData, progress, cancellation, error handling, haptics, callback protocol and coordinator remain unchanged. No original SDK, Journal, engine, importer, account schema or editor producer is modified.

## Product change

Production commit `1071919db566c427def199a1fc0d7d5881b7ce94` adds `FileDownloader.moveDownloadedFile(at:suggestedFilename:)` and calls it synchronously before the existing success callback.

Foundation creates a new `itemReplacementDirectory` on the incoming file's volume. The helper moves the exact original bytes into that owned directory. A successful handoff remains available for the existing asynchronous document-picker consumer. If the move fails, cleanup is limited to the new, unpublished directory created by that call; the original error still propagates through the existing UI path. Existing handoffs and shared temporary contents are never removed.

Valid suggested names are retained literally, including Unicode and percent characters. Missing, empty, dot, slash-containing and NUL-containing names use the single-component fallback `download`. The original URLSession file source is required to be a file URL.

Primary Foundation contract:
- https://developer.apple.com/documentation/foundation/filemanager/url(for:in:appropriateFor:create:)
- https://developer.apple.com/documentation/foundation/filemanager/searchpathdirectory/itemreplacementdirectory

These remain temporary handoffs, with the original temporary-file lifetime. This change does not claim persistence across app termination, successful document-picker export, HTTP status validation, session lifecycle repair or end-to-end App acceptance.

## Native validation boundary

The explicitly named `OriginalFileDownloadValidation` component links the three actual original App source files via source symlinks. It consumes the **full original** AnytypeCore and Loc packages and the original Logger/AppTarget closure, with the three original external revisions. The tiny source import only exports the same genuine Loc module that the App's GlobalImports supplies; no App protocol, Foundation type or SDK model is copied or substituted. Catalyst execution qualifies this component's UIKit/URLSession behavior, not iPhone/iPad or the document picker.

Original source baseline:
- `20d1340311b174f6dbeb0fdec6683450b7fde639`: three real-loopback HTTP fixtures, original product unchanged.
- `0c496519adf343ab7f495489306ab8cba670eaae`: only split a complex HTTP header expression into typed strings and Data.append. The three test method bodies and all production bytes remain identical.

Candidate:
- `46453cd1b094ba18230347a6c233bc8dacf9788a`: product repair plus the same original three methods and five additive methods.
- Original three-method prefix SHA256: `a6bbab44170c9b6396ea083b920efb00e994e211d55fb386a62c2f8f4caa5d29`.
- Candidate full fixture SHA256: `a18db44e14df3bcf08cdaf7c13aa7c7329abacd28aa139de8c85fbb6e50699a2`.

The three integration fixtures exercise real URLSession downloads against a loopback-only Network listener: repeated same-name downloads preserve both payloads, a preexisting owned witness is preserved, and binary bytes plus the original suggested filename survive success. The five additive methods use the actual production helper and real filesystem: missing/empty/dot names, path/NUL names, Unicode/literal-percent names, failure preserving a prior handoff, and 16 concurrent same-name moves. Unsafe-name cases are candidate-only and cannot execute against the destructive original path. Test teardown removes only known fixture files and a fixture-created UUID directory; it never removes a returned parent directory.

## Retained attempts and actual outcomes

| Attempt | Actual outcome |
| --- | --- |
| Baseline R1 | No native dispatch; process inventory timed out. |
| Baseline R2 | Actual Xcode27.0/Catalyst compilation, exit65, **0 test cases**. The original product and full Core/Loc graph compiled; the test HTTP header expression exceeded Swift type-check time. Full failure bundle retained. |
| Baseline R3 | No native dispatch; numeric UID/PID inventory also timed out. |
| Baseline R4 at original0c | Actual exit65 at04:10:54 UTC; **1 PASS, 2 FAIL, 4 assertions, 0 skipped**. The two original collision data-loss cases were reproduced. Full runtime preserved. |
| Candidate R5 at8f9 | Actual exit0 at04:16:10 UTC; **8 PASS, 0 FAIL, 0 skipped**. All75 inputs,4 source bindings and3 original pins were unchanged across execution. |
| App/document-picker/iPhone/iPad | **NOT_RUN**. |

R2 failure packet:
`/Users/m1/builds/pinkha-next-255b921a/file-download-preservation-evidence/original-component-baseline3-r2-compile-failure.tar.gz`
12,172,841 bytes, SHA256 `410b60827ee9f6b38740d4f8c913cf00a95760e7b0b57333ea3025b029472ecb`. Its internal `manifest.json` verifies every regular file and original symlink. It includes the complete xcresult/log and measured 75 inputs, four actual-source bindings and three dependency revisions. This is compile-failure evidence, not a runtime baseline success.

Native work uses the worker's existing exclusive 4ee cache only after earlier accepted artifacts are sealed. Before dispatch, admission retains observed UID/process headroom, actual memory, all active lease budgets, announced concurrent native forecasts and the 4 GiB shared OS disk margin. No simulator is booted, no resource limits are changed, and no foreign process, cache or lease is modified. Exact original baseline source remains in its isolated worktree while candidate source is prepared separately.

## Rollback and open gates

Reverting the two product changes restores the literal original flow; the regression fixtures and all failed attempts should remain for diagnosis. The bounded component correction has actual native acceptance and complete sealed failure/success artifacts. Root integration and archive verification are separate; App/device/document-picker acceptance remains open. Broader HTTP/error/session-lifetime observations belong to separately audited work, not to an unsupported success claim here.

## Sealed native handoff

Both packets contain complete measured source, exact original source symlinks, raw native commands/logs/xcresult, actual test tree, dependency identities and compiled test/Core/Logger/Loc runtime closure. Every regular file's byte count/hash and every symlink target was independently read back from each archive against its internal manifest.json. No hardlinks are emitted. The generated consumed lock is preserved exactly in original-consumed-package.resolved; qualified-native-inputs.json maps that one generated input for source integration.

| Packet | Bytes | SHA256 |
| --- | ---: | --- |
| original-component-baseline3-r4-catalyst.tar.gz | 126393206 | eabd2cc8b59485d19b3c0e85dde63386e7b29bad01d29d1b1e8ee1ec954dc900 |
| original-component-candidate8-r5-catalyst.tar.gz | 18201138 | 72de2bee9b325405d33c3c5f5ae9c8f5374f1b52873e7c3d5a33f179044e65f6 |
| original-component-baseline3-r2-compile-failure.tar.gz | 12172841 | 410b60827ee9f6b38740d4f8c913cf00a95760e7b0b57333ea3025b029472ecb |

All three are under /Users/m1/builds/pinkha-next-255b921a/file-download-preservation-evidence. Baseline R4 has2094 members; candidate R5 has482. The exact native75-input comparison proves that only the helper, view-model hook and additive fixture file changed; the first three method bodies are byte-identical. The frozen native candidate remains8f9a811a5653451764127264bb3cc04f18981933; later changes in this branch only add evidence and map the already sealed generated lock.

An initial external R5 receipt accidentally retained the baseline writer's literal exit65. The immutable candidate packet manifest and actual native result both correctly recorded exit0 throughout. The original erroneous receipt is preserved as candidate8-r5-packet.original.json (SHA2560d4c167660bb2edcf7653c37c42981a183b5a1666f72562f2f5fa813be682ba0); candidate8-r5-receipt-correction.json documents the read-only field correction. The packet itself, product/tests and native execution were not changed or replayed.

Root independently reviewed product1071919 and fixtures46453cd and found no source objections. This is an original component acceptance result; it does not replace full App, actual iPhone/iPad document-picker or TestFlight gates.
