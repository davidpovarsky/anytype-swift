# Managed native editor mode v1

Status: original native service and bound HTTP component gate PASS on
75e3e9ccb6c477f3dbabe5a30fc169bf52e05f2e, an isolated successor of native source
`061dde6aa875bd275e1f45ce0763bee6de0d59b1`. This is not an Apple runtime
qualification, structural editor activation, or three-application acceptance.

## Contract and authority

The optional original Go service is
`space.ManagedDocumentEditorModeService`, exposed through
`space.ObserveManagedDocumentEditorMode(ctx, capturedSpace, objectID)`.
The authenticated bound route is
`GET /v1/pinkha/bound/spaces/{spaceID}/managed-documents/{objectID}/editor-mode`.
It accepts no body or query parameters. The existing control token, expected
account/run headers and current native Space authority remain required.
Its capability is `managedDocumentEditorMode: 1` on the original global
Host discovery route and bound managed workspace route.

The response is the original typed
`unified-managed-document-editor-mode-v1` observation:

| Field | Meaning |
| --- | --- |
| contract | Exact versioned contract above |
| spaceId, objectId | Actual captured native Space and immutable native root |
| mode | `legacy` or `structural-required`; no inferred fallback |
| nativeFrontier | Original observed signed native head IDs |
| hasStructuralControls | Complete native proof found structural controls |
| currentReaderCheckedAtObservation | True only after the original current authority checks |

Account, network and host workspace binding are supplied by the original
captured native owner and SDK reference. The service does not replace the
existing creation-v2 or source-v1 logical identity. Original class-only P1
managed documents can have a verified legacy mode without acquiring an
invented creation-v2 identity. Source-v1 continues to require its complete
original signed bootstrap and actual account/network/Space proof.

## Meaning of the modes

`legacy` reports that the complete observed signed history contains no
structural controls. It is data from that observation, not a write lease, CAS,
receipt, new editor version, or assurance that a later frontier is unchanged.

`structural-required` means an ordinary legacy row projection must not be
presented as the current editable document. The existing original structural
discovery/read/epoch/group services must independently verify their complete
typed projection and qualification. This observation alone never enables
structural editing.

An unavailable, incomplete, corrupt, over-budget, cancelled or unauthorized
read cannot establish legacy mode. A host must retain unsaved drafts and
report unavailable or a compatible-editor requirement. Never flatten a
structural projection into legacy rows, synthesize `_ver`, replace a failed
observation with a cached mode, or silently rebase a queued intent.

## Bound read and write behavior

The original managed object/editor-row query/Markdown response paths check
mode before producing a private response and again before releasing it.
A verified structural mode returns HTTP 409
`managed_document.structural_editor_required`; unavailable mode returns a
failure, never a legacy projection. Normal current-reader buffering and
account/run fences are retained.

Legacy managed block creation/patch and new Unified mutations also check
mode. The native final append guard remains authoritative if the tree changes
after admission. The Unified mutation path first reconciles the exact
original intent in signed history, then gates a genuinely new dispatch.
Historic ACK recovery is not replaced by an error merely because the current
editor mode changed.

The identity, signed history/view, immutable asset listing/content, and exact
original operation recovery paths retain their existing purpose. Asset
uploads still meet native final write guards; exact same-asset reconciliation
is handled by the original implementation. No observer creates an operation,
journal, asset store, tree, session or native runtime.

## Rollout and qualification

All three application consumers must negotiate the same explicit SDK/native
contract before structural activation. A binary without this capability does
not prove that a document has no structural history. The accepted 061 source
profile and earlier d527 encrypted/managed products are immutable baselines;
this successor does not change those binaries.

The existing original structural qualification flags remain closed until the
actual native lifecycle and original editor/mount gates pass. Full
three-application acceptance is owned by PRO-03. Consumer file changes stay
with PRO-01/PRO-03. The new observation and native fences require focused
component/HTTP qualification on their exact combined source; previous
unchanged cohorts are reused with their original source scope.

## Exact request-shape follow-up

The no-query rule applies to the original URL, including an explicit empty query delimiter and malformed/empty pairs that Go's parsed query map omits. Source b9371eaca81e5027418c7a21ebf7af1d24c740e0 refuses these before entering the native read. One new method with seven syntax cases passed; exact input/result/log are in Native/ManagedEditorMode/query-r2. No earlier native HTTP cohort was repeated.

The HTTP mode boundary checkpoint is not the complete source-v1 prepared profile. Final assembly must include the qualified c17 source early no-op fence and the coherent source prepared/capacity guard successor. Native061 and d527 remain unchanged and do not advertise this newer mode capability.
