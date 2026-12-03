# Original renderer complete-window body editing — source implementation and remaining gates

## Authority and source boundary

This is a PRO02-owned source implementation checkpoint. It is NOT_COMPILED and NOT_RUN; it is not an Apple-artifact, live callback or UI acceptance receipt. The reviewed plan commit is 768cf936e4486b9e97f29c9cc7ee646e6a2d22d3. The isolated source parent is 44003a22c6db0b53df3cdb7f07d45d6663d49ced (parent 9980a1e903ebf266427dc6c575cbdee256907e64). Existing flat v2 and structural-preview providers/models/mounts, all Host/Go/Package/lock/Bridge/producer files, the original project, and the complete-profile generator remain byte-exact. No consumer-owned source is changed.

The complete profile points to native 884f17a5450f3d2a384a9572fafb6a0f2a36ad61, source manifest 9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f and profile 8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba. No actual Apple Lib for this source has been produced. Historical d527/R5 acceptance does not qualify this path.

## Concrete gap and existing original authority

TextBlockActionHandler already captures the accepted attributed text, UITextView.selectedRange and markedTextRange before its original PinkhaSerialTextEditQueue suspends, but the existing flat local-draft protocol transports only MiddlewareString. Its flat provider uses a UUID/UnifiedDocumentSnapshot/UnifiedAcknowledgement contract. Reinterpreting those as complete-window operation IDs or acknowledgements would lose source and authority information.

The existing complete Store already supplies all native operations needed here: retainedPendingOperation(), retainedCompleteKeyboardInput, readTorahQuoteInsertions, prepareCompleteKeyboard, commitCompleteKeyboard and completeKeyboardStatus. Calls remain inside the existing AnyNativeManagedWorkspace.performEditorOperation and AnyManagedWorkspaceService.withStructuralDocument borrow. The original protected journal, account/run/network checks, native whole-row capture, immutable proposal, original shared worker, signed receipt checks, current-read reconciliation and awaited revoke/drain are retained. No raw service, Store, journal or detached SDK task escapes that callback.

## Initial supported editing

The new mount explicitly selects the complete-window contract. It forwards only body edits for losslessly represented plain paragraphs and plain quotes. Native complete capture independently repeats source/type/lineage/whole-row/CAS/current-writer validation. Paragraph Return, structural backspace/merge, insertion, split, consume, move, type/style/mark changes, relation actions, attachments and other asset mutations remain typed unsupported actions in this first adapter; existing generic mutation services are never used as a fallback.

The projection reuses original structural order/topology and paragraph projection. It retains the complete AnyTorahQuoteRead, every opaque block/canonical byte blob and unknown JSON field, and all quote effects/source captures/metadata/assets/semantic anchors. Unsupported rows remain present in original order. Read-only visible text is supplied only where an original codec represents it faithfully; otherwise the original unsupported-row presentation is retained. The adapter never serializes a projected BlockInformation back into native content. Forced direction or rich semantics that the current original row cannot represent faithfully remain uneditable. Historical QuoteUTF8 never replaces the current edited body or becomes a CAS.

The public capability description and exact editable-row IDs describe this limited implementation. Actual writer readiness also requires the real native declaration and original production gates. It is not inferred from compatible text, a DATA corpus, a profile name, a successful import or a local preview.

## Captured input, queue and owner

A small optional UIKit-facing protocol carries an immutable value containing object ID, native block ID, MiddlewareString, actual UTF-16 selection and actual IME state. The complete receiver captures the current full native read and monotonic local draft revision before enqueue. Existing callers without this optional receiver keep their original callbacks and queue semantics.

The original row queue remains the serializer and may coalesce only undispatched whole-text inputs as it already does. A composing input is retained locally and cannot construct a native request or report save. The queue's actual returned task is retained for child-lifetime drain, including tasks that have not yet admitted native work. Every dispatched edit re-enters the original EditorDocumentWriteOwner before the existing workspace/Store path. Retirement prevents new admission immediately and drains all actually queued/admitted work without closing the parent engine/account.

The complete input is constructed once for the dispatched immutable capture using AnyStructuralCompleteKeyboardInput and the actual selection/IME/revision. A pending or failed operation retains its original complete request and native proposal. A newer draft is retained separately, never written over by a refresh, converted into an ACK, silently rebased to a fresh CAS, or used to retry the old operation. Conservative unresolved input is exposed to the caller for explicit resolution.

## Native save and recovery

A fresh save calls the original complete capture/prepare, then commits only the same prepared operation. Any error, cancellation, refusal, missing result or owner change retains the pending intent. A retry/reopen reads the exact pending ID and full retained input from the same protected journal. Status reconciliation never captures, prepares, sends another mutation, allocates another operation ID or refreshes the original CAS.

A saved event has its own complete-window type; it is not a UnifiedAcknowledgement. It is delivered only from an actual Store observation with a retained signed/native-observed record, the matching original operation and outcome, a current complete read, exact captured body readback and current original workspace/document lifetime. Transport completion, a local optimistic event, matching display text, a prepared proposal or a historical receipt without current readback cannot invoke onSaved. Historical receipts remain distinguishable from current editor state and from remote/global convergence. The original Store retains actual response bytes in its journal before its awaited postresponse lifetime check; the adapter does not change that ordering.

Read-only full-reference joins check account/workspace/Space/logical ID/object ID, native run/generation/network and before/read/after frontier. A successful write legitimately changes its frontier; its post-write join checks the actual current read against the authenticated after observation, not an erroneous before==after requirement. Events only invalidate the current observation. They never supply rows, CAS, a writer grant or an ACK. Events during local drafts/pending work are retained as invalidations without overwriting those inputs.

## Exact source allowlist

Modified original UI leaves:
- Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockActionHandler.swift
- Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockViewModel.swift
- Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentConfiguration.swift
- Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift

New implementation leaves:
- Anytype/Sources/PresentationLayer/TextEditor/Assembly/Page/EditorCapturedTextInput.swift
- Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteEditorState.swift
- Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteProjection.swift
- Anytype/Sources/Models/Documents/Managed/ManagedAnyCompleteDocument.swift
- Anytype/Sources/PresentationLayer/TextEditor/Managed/ManagedAnyCompleteOperationProvider.swift
- Anytype/Sources/PresentationLayer/TextEditor/Managed/ManagedAnyCompleteInputReceiver.swift
- Anytype/Sources/PresentationLayer/TextEditor/Managed/AnyManagedCompleteOriginalEditorMount.swift

New tests and documentation:
- AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteEditorTests.swift
- AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteVectorCorpus.swift
- Tools/ManagedDocuments/OriginalRenderer/CompleteWrites/PLAN.md
- Tools/ManagedDocuments/OriginalRenderer/CompleteWrites/source-inputs.json

No other source path is authorized by this plan.

## Implemented delivery boundaries

The four original UI changes are optional. TextBlockActionHandler keeps every existing fallback line; its new branch is entered only when the injected original localTextDrafts also conforms to EditorCapturedTextInputHandling. It snapshots the original AttributedTextConverter output, selectedRange and markedTextRange synchronously, then hands the submission to the existing row queue. It rejects structural or programmatic mutations before the original mutation callback. The original scalar/IME/native input validation is repeated downstream. The optional UIKit replacement is bounded before acceptance to the same 65,536 UTF-8 byte body limit; unsupported text is not silently truncated.

TextBlockViewModel obtains a per-row restriction only from the optional document protocol. The configuration defaults it to false. TextBlockContentView combines it with the original cell lock and reapplies that combination after the original styler. A row becomes read-only during a pending/dispatching/reconciling complete operation. This presentation restriction does not grant a native writer lease.

The new document retains all actually queued text tasks and its actual shared read task. Revocation permanently retires the document and original owner, prevents new native admission and awaits those tasks and the original lifetime. It never closes the parent engine from inside its callback. The mount registers that same revoke/drain pair with the original workspace.

The receiver obtains EditorDocumentWriteOwner.performMutation at dispatch time, after queue coalescing. It does not reserve a one-use scheduled write for every superseded keystroke. The document retains the immutable native request before the first await. Only an actual prepared Store phase leads to commit of that same operation. Unknown/pending/refused outcomes do not cause a second append. A save observation returns through the original write owner's awaited postflight and validateDocument before the document can invoke onSaved.

Reconciliation has the same ordering: original performRead, same retained request/proposal, native status and complete current read, original read-owner postflight, then saved-evidence admission. The Store's retainedCompleteRecord excludes prepared records because they do not have NativeRecordObserved=true. Thus a prepared record cannot accidentally be relabelled as a saved observation.

An event during a write remains an invalidation. Only a separately authenticated current Store read with the exact latest invalidated frontier can cover that event. No event supplies rows, a new CAS, an ACK or a capability. A stale or differently invalidated result stays unresolved. Drafts accepted before the first dispatch are coalesced only by the original queue. Any later retained draft keeps its original native base and is never silently rebased after an earlier save.

The public retained state exposes currentRead, capabilities, pendingRequest, the whole original proposal, last native observation, and unsent drafts with original mark bytes, selection, composition state and native base. Close refuses pending or unsent input. Unsent UIKit drafts are in-memory retention, not a claim of crash durability; native prepared/pending operations belong to the original durable journal. This first adapter does not add a discard/rebase/import API or silently clear unresolved input.

## Exact focused source controls

All three new methods are in AnytypeTests/ManagedOriginalEditor/ManagedAnyCompleteEditorTests.swift and are uncompiled/unrun:

| Method | Meaningful boundary | Limit |
| --- | --- | --- |
| testActualUIKitCapturePreservesSelectionAndDefersMarkedInput | Real UITextView Hebrew/emoji/NFD capture; whole UTF-16 scalar and split-scalar refusal; immutable queued input after view reuse; actual setMarkedText/unmarkText with the original row queue and optional submission gate | The dispatch counter is UI DATA, not a Store, native ACK or saved callback. If UIKit does not expose the required marked range, the control fails; there is no simulated fallback. |
| testCompleteProjectionRetainsOpaqueSourceAndHistoricalQuoteAfterBodyEdit | Both genuine native creation-v2/source-v1 cases; full native/editor JSON and canonical bytes retained, row order preserved, original natural quote body shown, opaque paragraph retained read-only, historical effect/source unchanged after current body edit | No anyenc parser, fabricated projection or ability to mutate an opaque row is added. |
| testOriginalPendingProposalColdReopenAndCurrentReadbackStayBound | Genuine original Darwin protected journal; exact exported complete request/full proposal bound once, local pending mark, all owner references dropped before cold reopen; immutable retry refusal; actual stored/status/readback DATA accepted and prepared/before/foreign/mismatched DATA refused | The journal receives no manual observe or manufactured ACK. Pure DATA matching does not claim actual live onSaved delivery. The same-process owner reopen is not an OS-process restart. |

The second test uses the original native style projection as closed display DATA. A quote is editable only with the exact native natural-direction/natural-alignment style, active lineage effect, correct birth/origin and original codec agreement. Forced/unknown style remains retained and read-only. The historical effect's QuoteUTF8 is never used as current edited body or CAS.

The loader is derived from the unchanged original NativeStructuralCompleteVectorCorpus loader. It requires exactly two root cases and nine original roles each. It refuses absent, malformed, noncanonical, symlinked, oversized or hash-mismatched DATA and never skips. It requires these seven externally admitted values:

- PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS
- PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS_SHA256
- PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_COMMIT
- PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_MANIFEST_SHA256
- PINKHA_STRUCTURAL_COMPLETE_NATIVE_GATE_INPUT_SHA256
- PINKHA_STRUCTURAL_COMPLETE_NATIVE_RESULT_SHA256
- PINKHA_STRUCTURAL_COMPLETE_ROOT_QUALIFICATION_SHA256

The future root-owned controller must independently join the successful producer result, source/input/selection closure and root DATA qualification before supplying those pins. The loader does not invent a success schema, infer qualification from a manifest or give exported DATA native authority. Existing R7 DATA provenance remains historical and explicit; it is not relabelled as source 884 or as an Apple runtime.

The journal component preserves its private owned directory on any thrown or recorded XCTest failure. On success only that component's directory is removed. It does not read credentials, open a native engine, create a real native account, or send a request.

## Finite future compile/test intake

There is no generator/compiler/test/runtime command executed by this checkpoint. Root may later generate the original framework/test target using the unchanged original generator at 44003, explicitly passing BOTH new test-source leaves. The generator adds current original filesystem-synchronized Sources; no project/Package/lock or generator membership workaround is part of this change. The generated module/test target remain PinkhaAnyOriginalEditor and PinkhaAnyOriginalEditorTests.

Use the explicit verified-unified-managed-complete-v1 profile and its one ManagedCompleteMiddleware/Lib.xcframework owner, not the old d527 seven-input artifact. The original eight-input policy call, runtime version/profile check, single Protobuf/Lib ownership and original parent application/session remain unchanged. A later activation candidate has a new source/profile/artifact identity as explained below; it must not masquerade as 884.

The finite new component selection is the three methods above. The already queued structural DATA8 may run once on the single coherent latest renderer build under its separate root admission. The old flat/codec/projection/preview bodies and their original proof stay byte-exact, so this checkpoint does not request a replay of their unchanged cohorts. The historical d527 R5 original UIKit pass remains attributed to d527. The new optional row restriction and complete write callback are not qualified by that historical pass.

A later genuine production-mount gate is still required. It must use the original runtime/account/session/protected journal and real UIKit row, real selection/composition, native complete capture/prepare/commit/status, actual callback order and current complete read, then original owner retirement/drain/reopen. It must show no callback before actual delivery/current qualification, retained pending input after interruption, no save after revocation/generation change, and preserved opaque fields/source/effect/asset/anchor bytes. No placeholder live test or synthetic Store observation is supplied here. Root owns its exact source and runtime admission after the artifact/declaration dependencies are resolved.

## Precise production activation path and ownership

There is no dynamic activation switch that reads a qualification receipt. Native source 884 has literal false declarations in any/internal/server/handlers_pinkha_structural.go, structuralHTTPCapabilities, lines 128–142:

| Declaration at 884 | Existing production consumer | Current result |
| --- | --- | --- |
| runtimeQualified=false; keyboardActivated=false (130–131) | AnyStructuralDocumentStore.connect, lines 58–88, and the original mutation path | Production Store connection is refused. |
| completeWindowRuntimeQualified=false; completeWindowActivated=false (141–142) | AnyStructuralDocumentStore.requireCompleteService and this provider's requireWriter | Complete body mutation is refused. |
| torahQuoteRuntimeQualified=false; torahQuoteActivated=false (135–136) | Original quote insertion mutation path | Quote insertion remains separately unactivated; this adapter does not insert quotes. |

The same native declaration advertises actual service interfaces; this source does not alter any declaration. The provider requires the four original/complete body flags as well as real service availability. R6 paired status/drain acceptance, DATA/export receipts and a compiled or signed Apple Lib cannot change those booleans.

The retained AnyManagedStructuralNativeTests fixture is explicitly guarded by DEBUG/PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE and pins the original structural profile. It is not a complete-profile production mount test. The existing PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE constructor is status/read only and refuses complete mutations. Neither is used as an escape hatch by this adapter.

To make a production complete mount usable, the remaining root-owned work is explicit:

1. Join the actual native semantic/component/HTTP proof, genuine paired Swift status/drain result and exact latest Apple product/runtime/ABI qualification. Keep their individual scope and failures. These are reviewed prerequisites, not a receipt-triggered capability grant.
2. Prepare a separate, reviewable native declaration/activation candidate on the qualified source line. The actual source locations above must change only under root's explicit release-qualification decision; retain every account/run/network/current-reader/current-writer/ACL/frontier/journal/CAS check. Record the exact prerequisite receipts and which native contract each declaration now represents. UIKit acceptance remains a separate pending claim until the candidate is exercised. No such native candidate or declaration change is implemented here.
3. Because that candidate differs from 884, freeze a NEW full source manifest/profile/version and build a matching single-runtime Lib through the original ProductNative pipeline. The existing 884 descriptor must remain immutable. Exact original entry points are Tools/ManagedDocuments/ProductNative/freeze_managed_complete.py, materialize_managed_complete.py, build_managed_complete_apple.py and runtime_managed_complete_go.py; their profile is managed-complete-profile.json. Root/native source owns the declaration; the original producer owner owns its new immutable source/artifact packet.
4. Join that exact new identity into the original Swift profile owner, including Modules/ProtobufMessages/Sources/PinkhaUnifiedManagedCompleteRuntimeProfile.swift and the existing runtime/version checks and explicit selector mapping. The six original selector manifests/Bridge routing remain one Lib and one original eight-input call. The producer, profile/Bridge and renderer generator owners must approve any identity update; this UI seam does not invent a fallback or silently broaden an old profile.
5. Use the candidate in the genuine production mount gate above, before release promotion. Root must retain its actual result, first delivered native receipt/current read, original owner/drain/reopen and refusal controls, then issue a separate release/capability decision. A failure leaves production promotion unqualified. This is how the production path is tested without pretending that the old false 884 declaration already enables it.

The current false declarations therefore remain an honest, explicit pending dependency. This source supplies real forwarding and readiness, not an automatic activation mechanism. No new engine/session, writer implementation, acceptance constructor, capability override, native ACK or consumer-owned UI is introduced.

## Source custody and unchanged boundaries

source-inputs.json binds the exact four modified UI leaves, nine new Swift leaves, this guide, the reviewed 768cf plan and the original 44003 baseline. It records original callee/body/mode witnesses, the native capability source, all 27 unchanged Package.resolved files and the finite selectors. Its own digest and final commit belong to the external source packet, avoiding a self-referential manifest.

Static checks are source-only: exact membership and hashes/modes, original callee and lock equality, original handler fallback insertion shape, original loader derivation, test declarations, and ordinary diff whitespace checks. They are not a Swift parse, type check, test, runtime or artifact qualification. No raw logs, private configuration, credentials, signing material, journals or native DBs are copied into this packet.
