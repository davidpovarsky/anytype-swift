# Original Quick Capture: retain an empty read when deletion is not conditional

## Result and acceptance boundary

The automatic `deleteDraftIfEmpty` path no longer sends unconditional `Object.ListDelete` after reading an empty `ObjectShow` snapshot. It preserves the original draft, its recovery pointer, discovery state and last capture Space, and returns `false`. The original coordinator removes its draft indicator only after a `true` acknowledgement, so the existing callsite remains coherent without any coordinator change.

Explicit user-selected `clearDraft` still uses the original deletion API and acknowledges only a successful original response. Failures and cancellation before dispatch retain the recovery pointer; an acknowledged mutation is not undone or replayed. No store, schema, producer, editor, native permission, API replacement or local surrogate transaction was added.

This is a bounded service-level data-loss prevention fix. Automatic empty-draft cleanup remains incomplete until the original engine exposes and qualifies an actual conditional delete capability. No guarantee is made about unrelated engine cleanup or cross-client transactions. Native Service/App execution is **NOT_RUN**; syntax parsing is not typechecking, test execution, App or device acceptance.

## Original contract and the race

The original service read an empty native object, then awaited a delete request containing only object IDs. An edit can arrive after the captured read and before deletion. A second read only moves this window. The inspected original `Object.ListDelete` Request has no expected revision, expected content or emptiness condition. The original `Object.Close` Request carries context/object/Space identities and responds with an error, without a conditional-delete acknowledgement. The `editorDeleteEmpty` creation flag is not an exposed conditional deletion authority in this service. No change to these original contracts or their owners was made.

The new late-edit fixture returns a captured empty native `ObjectViewModel` after replacing the fixture's current native object with nonempty content. It requires zero deletion attempts, complete retained native readback and the original recovery pointer. This is the genuine original protocol unit-test boundary, not a live remote-client or engine test.

## Preserved baseline and fixture changes

Base: `72671ff6ba5a520a71e7edd32016c0fafd939192`. Fixture baseline: `715efa0c4469d9f856fe9a80c6b48160fd1b2613`, preserving that product and all previous 36 method bodies, with five additive original-service fixtures. Baseline runtime was not run and is not reported as a native red result.

The five additions cover empty snapshot retention, a late content change, the native flag's lack of delete authority, repeated cleanup followed by reopening the same draft without another creation, and explicit discard after retention. All five bodies remain identical in the candidate.

Three legacy expectations were corrected explicitly. The old positive delete and failed-delete tests now call original explicit `clearDraft`, retaining their exact deletion acknowledgement and pointer-preservation assertions. The replacement-pointer cleanup test now expects `false` and additionally requires zero delete attempts. The other 33 prior method bodies are unchanged. There are 41 methods; one existing method is parameterized, so no runtime case count is inferred before execution.

## Actual checks

Two original Swift grammar commands exited zero at 2026-12-06 02:37:52 UTC on Mac1 with both input hashes stable. Full command arrays, numeric UID/process budget, memory/disk observations and unchanged source hashes are in `candidate41-grammar.json`. No simulator or full compiler/test job was started. The baseline-preparation controller's initial overescaped-count assertion failed before any file write and is retained separately; its count expression was corrected before the successful baseline commit.

The genuine Service closure is not supplied by the original sealed model frameworks alone. Two App protocols are embedded in held producer files; the original App Factory declarations expand the full participant/Space/type graph. `original-app-closure.json` records exact paths and seams. No copied protocols, substitute Factory defaults or fake SDK models were created to manufacture test success. Root owns the separate real original SDK helper49 route and the original App-owner validation window.

## Ownership and source custody

Task `1221197136872400`, conversation `conv-255b921ab603498188a57fe1ea49dfdb`, agent `agent-3f0aa566e5f5467cb3a39b8f30884658`, run `chat-f5a7a372d31b4181a25a185af4a8ccc8`. Fresh Asana, HB, GitHub, both Mac inventories and GCP worktree checks are retained in `ownership.json`. Only original QuickCaptureService, its original ServiceTests, and this evidence directory are changed. The 72671 source, original coordinator, localization values, helper30, original Draft19, SDK/Go/Journal and all foreign workspaces remain preserved.

Isolated source: `/Users/m1/builds/pinkha-next-255b921a/quick-capture-empty-cleanup`.
Branch: `codex/chatgpt-wave15-next-quick-capture-empty-cleanup-20261206`.

Canonical Git evidence path: `docs/validation/20261206-next-quick-capture-empty-cleanup`. The existing repository tracks both capitalized and lower-case documentation roots. The case-insensitive checkout materialized the new directory physically under `Docs/Validation`. Productc380 and its remote readback succeeded before postflight detected unstaged evidence. An explicit sparse add staged only this new directory under the existing lower-case Git index spelling. The path/index postflight failures are retained. No existing path was renamed, no repository case setting changed, and no native check was replayed.
