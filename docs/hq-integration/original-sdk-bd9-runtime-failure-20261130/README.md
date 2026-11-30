# bd9 original consumer launch failure: retained causal evidence

This packet preserves the actual failure of SDK source `bd9f405238e466d3a988f104fc18d2098cc29bf2`, run `46335203733`, Debug job `141573865743`. Full SDK acceptance remains false; both Release variants were skipped.

## Actual result

The original framework and external consumer compiled. The consumer's strict signature, relocatable install-name checks, owned simulator boot, bootstatus and installation passed. The original English launch then timed out after 30 seconds, with return code -15. No English or Hebrew nonce-bound runtime observation was verified, so the subsequent shared-runtime ownership qualification was not reached.

The original simctl stdout and stderr are empty. The original application stderr is empty. The bounded failure capture observed four empty streams and zero attributable crash reports. It scanned four report-directory entries; this is a bounded observation, not a complete guarantee about later crash delivery.

## Distinct observation times

- The launch ran from 02:08:04.189114 to 02:08:34.346375 UTC on 2026-11-30.
- The bounded capture completed at 02:08:34.763850 UTC. Its stream snapshot recorded zero bytes in all four streams.
- By immutable archive retention, application stdout contained 92 bytes: the native middleware build banner for source `04e0ab2c916542597a40f3a84669cee7fc44d529`.
- The exact later write time is not retained. The date inside that banner is a native build stamp, not the process launch timestamp. The evidence does not distinguish buffered output from delayed execution.
- The other three archived streams remain empty. There is no inferred launch success, successful nonce observation, crash diagnosis or SDK acceptance.

## Authentication and preserved reader failure

One full streaming read of private asset 810744273 reused the already authenticated first 2 MiB and fetched the remaining range once. No native payload was extracted or retained.

The executed reader completed its compressed-byte/digest assertion, trusted index identity/digest assertion, and exact comparison of all 6,979 original member rows and 2,175,759,075 uncompressed bytes. It then reached a later assertion requiring a snapshot stream to remain equal at archive time. That assertion correctly exposed the 0-to-92-byte stdout difference and the reader exited 1. Its original failure and executed source are preserved here.

The separate temporal assessment records those two observation times. It does not rewrite the snapshot or turn the failed SDK run into a pass. Every one of the 13 retained causal files independently matches the original trusted index. Their combined size is 8,828 bytes.

Original compressed asset SHA256:
`2053facca788f94114375e94a2ea5c56982150e0be10eb97b562b65f78a393b6`

Original complete index SHA256:
`573d9acea4e13295838eda8c951ac9f02ed5bbb1cf86d3325f7b82bb19c73346`

The original index remains in the private raw asset and the owned Windows readback directory. This small packet includes its immutable digest and the exact 13 selected rows.

## Source comparison

The complete a0e-to-bd9 diff changes ten control/workflow paths. The Anytype, Modules, Dependencies, OriginalEditorFramework, Consumer, Tools/Hanlin and Anytype.xcodeproj trees are identical. The original framework/runtime driver, boot/install helper, failure capture, native-input selector and observer are byte-identical.

The workflow did add focused ownership/transport controls before the SDK driver; that step actually passed. Updated control metadata was also part of source admission. The changed product ownership verifier is called only after the complete framework/runtime driver succeeds, so it was not reached in this failed run. Upload naming and error reporting apply to terminal retention; the five actual prelaunch download/native-restore function bodies are unchanged.

These observations narrow the changed-code boundary. Source equality does not establish binary identity, identical runner conditions, equal startup timing or the cause of the timeout.

## Scope

No producer source was patched, no SDK/native/simulator execution was started, and no workflow was dispatched or cancelled during this diagnosis. The earlier successful three device-export fixtures and 15 refusal controls remain separate evidence. The active producer owner retains execution ownership.
