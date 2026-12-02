# Original renderer complete-window body editing — source plan

## Authority and source boundary

This is a PRO02-owned source implementation plan, not a compiler, runtime, Apple-artifact or UI acceptance receipt. The isolated source parent is 44003a22c6db0b53df3cdb7f07d45d6663d49ced (parent 9980a1e903ebf266427dc6c575cbdee256907e64). Existing flat v2 and structural-preview providers/models/mounts, all Host/Go/Package/lock/Bridge/producer files, the original project, and the complete-profile generator remain byte-exact. No consumer-owned source is changed.

The complete profile points to native 884f17a5450f3d2a384a9572fafb6a0f2a36ad61, source manifest 9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f and profile 8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba. No actual Apple Lib for this source has been produced. Historical d527/R5 acceptance does not qualify this path.

## Concrete gap and existing original authority

TextBlockActionHandler already captures the accepted attributed text, UITextView.selectedRange and markedTextRange before its original PinkhaSerialTextEditQueue suspends, but the existing flat local-draft protocol transports only MiddlewareString. Its flat provider uses a UUID/UnifiedDocumentSnapshot/UnifiedAcknowledgement contract. Reinterpreting those as complete-window operation IDs or acknowledgements would lose source and authority information.

The existing complete Store already supplies all native operations needed here: retainedPendingOperationID, retainedCompleteKeyboardInput, readTorahQuoteInsertions, prepareCompleteKeyboard, commitCompleteKeyboard and completeKeyboardStatus. Calls remain inside the existing AnyNativeManagedWorkspace.performEditorOperation and AnyManagedWorkspaceService.withStructuralDocument borrow. The original protected journal, account/run/network checks, native whole-row capture, immutable proposal, original shared worker, signed receipt checks, current-read reconciliation and awaited revoke/drain are retained. No raw service, Store, journal or detached SDK task escapes that callback.

## Initial supported editing

The new mount explicitly selects the complete-window contract. It forwards only body edits for losslessly represented plain paragraphs and plain quotes. Native complete capture independently repeats source/type/lineage/whole-row/CAS/current-writer validation. Original Return/backspace, insertion, split, consume, move, type/style/mark changes, relation actions, attachments and other asset mutations remain typed unsupported actions in this first adapter; existing generic mutation services are never used as a fallback.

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

## Focused validation plan

Source controls will cover captured nontrivial UTF-16 selection and split-surrogate refusal; composing input retention/no dispatch; superseded/later input preservation; exact complete request/proposal/pending/status/current-read joins using the original root-qualified native 18-role DATA corpus; unsupported-row and opaque effect/source preservation; and saved-event refusal for incomplete, mismatched or non-current evidence. Test DATA is never an HTTP envelope, capability grant or manufactured native ACK. A pure join test does not qualify a live callback.

Original native R12 proofs, original complete-window native DATA/export proofs, original actual HTTP proof and current Foundation component receipts remain scoped to their actual inputs. None supplies an Apple artifact or original UIKit mutation pass for this new adapter. Actual compile and genuine original UI/native acceptance must be separately admitted by root after the latest single-runtime Lib and exact source assembly are ready. The genuine gate must enter the production mount, capture actual UIKit selection/composition, exercise the original native body edit and status/reopen, verify the original callback/receipt ordering, and preserve all source metadata. A status-only test constructor cannot enable writing.

## Native qualification still required

The source 884 capability declaration retains runtimeQualified=false, keyboardActivated=false, completeWindowRuntimeQualified=false and completeWindowActivated=false. The existing connect/requireMutation path therefore deliberately refuses this mount until the original native qualification/activation mechanism is explicitly completed and approved. No existing DATA/import/HTTP-status receipt turns those values true. This implementation adds real forwarding and readiness; it does not add an acceptance constructor, capability override, second engine, new native writer or fabricated binding.
