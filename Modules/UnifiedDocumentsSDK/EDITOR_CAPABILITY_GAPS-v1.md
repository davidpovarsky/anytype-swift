# Original editor capability map — version 1

Contract owner: PRO-02. Consumer and final integration owner: PRO-03.

This is a source-pinned capability and implementation-gap document. It does not
turn an available source symbol, a package compile, or a component fixture into
accepted original-editor behavior. Hosts must continue to discover native
capabilities and enforce the actual document/session/renderer admission checks.

## Audited inputs

| Input | Exact commit | Meaning |
| --- | --- | --- |
| Current Swift renderer, provider boundaries, Unified Documents SDK | `55f42a9575205174ea71124ec572648c2e09d4ef` | Current original `EditorPage` source, with explicit managed provider injection. The first generated-framework gate was pending when this map was written. |
| Original Any native implementation | `bf7729c1bf10a39371f8faad84ff11604eb216f5` | Read-only inspection of original block, managed mutation, file, property, link and structural APIs. No native source or capability flag was changed by this work. |
| Accepted earlier SDK-to-native creation-v2 gate | Swift `4b2ca0797d093ea88e681384fd8e13be8a5d737a`, native `d5279d963e2ae43d554956981fd7e484e19bdfe4` | R12: one actual SDK native test passed in 18.976 seconds. It covers the existing managed API, not the newly assembled original `EditorPage` renderer or the proposed code-row hook. |

The additional code-body slice described below is an additive candidate over
the Swift input above. Its commit and test receipt must be recorded separately.
The frozen first framework source and its test inputs must remain identifiable.

## How a host should report support

Keep three decisions separate:

1. The native engine supports the required original operation in the current
   account, network and Space.
2. The shared SDK has a lossless, authenticated, durable provider for that
   operation and its uncertainty/reconciliation behavior.
3. The selected original renderer has an admitted input and presentation path
   for that document component.

Only their intersection is editable. A known native block can be editable in one
host and read-only in another. A missing renderer/provider capability must keep
the original native record and opaque envelope, display the original unsupported
cell or an admitted read-only view, and report that a compatible editor is needed.
It must not flatten or delete the unsupported data.

Recommended user-visible states are **editable**, **read-only**, **requires a
compatible editor**, and **save awaiting verification**. A generic disabled menu
is not evidence that a requested editing capability has been implemented.

## Capability matrix

| Capability | Original renderer/provider seam | Existing Any native operation | Current managed boundary and next requirement |
| --- | --- | --- | --- |
| Paragraph body and supported inline marks | `TextServiceProtocol.setText` / `setTextForced`, `BlockActionHandler`, `TextBlockActionHandler`, `AttributedTextConverter` | Managed `mutations` action `text`: one `editor_blocks` text field, original document CAS, stable operation ID and signed native history proof | The managed codec supports bold, italic, strike, inline code, HTTP(S) links and already scoped semantic-marker links. The original journal retains the exact request. Actual original-renderer interaction still needs its own gate. Underline, colors, object/mention marks and unknown protobuf fields are refused rather than discarded. |
| Text selection and formatting toolbar | Original `EditorPageController`, text row, markup and accessory views | Selection is local UI state; supported formatting becomes the same text-field mutation | Preserve the original UI. Per-selection supported inline marks use the existing text path. Blanket multi-block `BlockServiceProtocol.changeMarkup` remains unsupported; a visible toolbar alone does not establish each action. |
| Existing code block body | Original `CodeBlockViewModel`, `CodeBlockView`, `TextServiceProtocol.setText` | The same signed text mutation can update an existing native `type: code` record without changing its ID or `style.lang` | Additive literal-code slice only: capture the exact literal string before scheduling, bypass syntax-highlight attribute conversion, retain raw style/metadata, and use the existing text queue. Language changes, code block creation and structural editing are separate capabilities. Opt-in defaults to false. |
| Existing heading body | Original text row plus `AttributedTextConverter` | The same native text CAS exists; heading kind and level are separate native fields | Still read-only in the managed projection. The original converter infers bold from `UIFont`, so heading typography is indistinguishable from explicit inline bold without a separate semantic extraction seam. Stripping all bold marks would lose content. |
| Heading level, code language, checkbox state, list kind and writing style | `TextServiceProtocol.setStyle` / `checked`, `BlockServiceProtocol.setAlign` and related methods | Native conditional block PATCH accepts validated dotted field changes. `AnyEditorDocumentStore.prepareWritingStyle` already models original direction/alignment fields | Legacy bound PATCH has no operation ID or historical reconciliation contract. Current shared mutation actions admit text and four builtin object properties only. Add a qualified signed field-mutation action before enabling these controls in the managed shared editor. Preserve every untouched style key. |
| Add, split, merge, reorder, duplicate and delete blocks | `BlockServiceProtocol.add`, `delete`, `move`, `duplicate`, `replaceBlock`; `TextServiceProtocol.split` / `merge` | Original `editor.CreateCurrentWriter`, conditional `editor.Patch`, generic `editor.Delete`, and the separate explicit structural activation/group service | Managed bound POST/PATCH exist, but create can lose its generated-ID response and the bound grammar has no block DELETE. Generic create/delete do not supply the shared signed idempotent operation contract. The structural service has explicit qualification gates described below; do not bypass them. |
| Attach, list and read binary assets | `FileActionsServiceProtocol` is the original UI service family | Actual managed asset attach/list/content APIs with scoped proofs and bounded exact bytes | Shared SDK storage is implemented. UI file presentation and insertion into a document are distinct. `attachAsset` success does not imply that a native body block was created. Retain the original upload CAS and operation ID for replay/reconciliation. |
| Image, file and PDF body presentation | Original file/image views, `FileActionsServiceProtocol.uploadDataAt` / `uploadFileObject`, document `targetFileDetails` | Native image text / original `any://f/…` references and native file IDs; managed asset bytes remain original data | Original file views currently expect Heart `FileDetails.targetObjectId` and `OpenedDocumentsProvider`. A native file ID cannot be cast to a Heart object ID. Provide scoped actual-file metadata/content through an explicit original view/provider seam; do not start a Heart account or upload another copy. |
| Tables | `BlockTableServiceProtocol.createTable`, row/column insert/delete/move/duplicate/sort | Native `type: table` record stores the exact table text; original Markdown parser/renderer preserves that record | No qualified table editing adapter exists. Heart table controls address their row/column/cell graph, while the audited Any representation is one native record. Inventing mutable Heart cell IDs or flattening a richer table is not an implementation. Preserve the raw record until the original structural representation/provider is qualified. |
| Custom metadata and relation writes | `DetailsServiceProtocol.updateDetails`, `ObjectActionsServiceProtocol`, `BlockServiceProtocol.createBlockLink` | Original `Space.Properties().Update`, schema owners, object/collection APIs, and native relation-format validation | Current shared properties action supports only native `any.name`, `any.description`, `any.icon` and `any.tags`. This is not arbitrary relation support. A future adapter needs verified native schema/owner identity and a durable signed mutation contract; Heart relation keys cannot be copied as authority. |
| Outgoing links and backlinks | `AnyNativeComputedRelationStore.read` over `AnyNativeObjectLinks` | Original complete native links/backlinks query | Read-only provider exists and explicitly reports `permitsDestinationWrites == false`. A derived index result must not become a new mutable property or a second link index. Preserve canonical native targets. |
| Torah source anchors and Annotation Exchange | Original registered Annotation Exchange identity/locator/ledger, optional immutable provenance carrier | Existing source and provenance boundaries retain original bytes; native source-v1 supplies a separate deterministic source-derived identity | Do not cast a native source logical UUID to an annotation UUID or invent a canonical locator. Preserve `bkId`, `contentId`, `TextLocator`, annotation UUID, source revision and UTF-16 selection provenance through the original provider. Semantic navigation remains unqualified until PRO-03 verifies that provider. |
| Hanlin MiniApps and opaque payloads | Original Hanlin contracts and their original providers | Native raw records and immutable opaque carrier bytes are retained | Read/preserve is not an advertised MiniApp mutation adapter. Do not decode and rewrite unknown data through a reduced editor DTO or instantiate a second engine. |

## Exact native guard boundaries

`any/internal/server/handlers_managed_document_bound.go` registers bound managed
block POST and PATCH after the actual account/run/Space/managed identity guard.
PATCH requires both `ifVersion` and `ifStartedAt`. The original
`any/internal/editor/pinkha_patch.go` validates all dotted paths and rejects
overlapping paths before append. These checks are valuable, but they do not add
the stable operation trace and read-only reconciliation that the separate shared
`mutations` endpoint provides.

`any/internal/api/blocks.go` does not accept an operation UUID or `TraceIds` in a
legacy block-create/patch request. The handler cannot be treated as idempotent
by placing a UUID in a local wrapper. `AnyNativeBlockCreator` uses the original
protected creation journal and preserves an uncertain lost generated-ID reply;
its managed helper currently admits only the initial canonical paragraph.

`AnyStructuralDocumentStore.connect` correctly requires the full original
structural contracts, explicit epoch support, inverse capability and both
`runtimeQualified` and `keyboardActivated`. At the audited native pin,
`any/internal/server/handlers_pinkha_structural.go` explicitly returns **false**
for both flags. Its original keyboard capture admits plain unmarked
edit/return/backspace, not arbitrary tables, files or rich mark operations.
Source availability is not permission to switch either flag in Swift, use an
unconditional route, or mix a new structural epoch with unrelated legacy writes.

## Additive literal-code contract

The managed operation bundle gains the renderer admission flag
`permitsLiteralCodeText`, defaulting to `false`. This flag is neither a native
write lease nor a global capability. The original factory may enable it only
after wiring its actual code row to the literal input path.

The pure helper accepts `capture(literalText:)` and returns an exact
`MiddlewareString` with no marks. It enforces the existing 65,536-byte UTF-8
limit and refuses NUL. It does not accept an attributed string and does not strip
marks supplied by arbitrary callers. The general managed inline codec continues
to reject rich marks on a literal code body.

The original code row must capture the literal string and register the observed
draft synchronously before creating its asynchronous task. Its captured route
must avoid `AttributedTextConverter`: `CodeBlockView` uses Highlightr fonts and
colors that describe syntax presentation, not inline semantic formatting.
Dispatch then uses the same one-document original outbox, original UUID/base CAS,
current owner checks and read-only reconciliation as paragraph edits.

The model projects `BlockText.Style.code` using the original native block ID.
It passes the exact native `style.lang` string into the original renderer's `lang`
display field. An unrecognized language uses the original plain-display fallback;
the raw language remains unchanged in the native snapshot. Unknown style keys
remain unsupported/read-only. Unknown root fields, sibling records, metadata,
opaque bytes and provenance remain retained. The body write changes only `text`.

The smallest component gate covers explicit opt-in, literal Hebrew/NFD/NFC and
Markdown-looking text, no-op behavior, marked-code refusal before dispatch, and
unchanged native ID/language/opaque fields. The affected earlier intrinsic-font
refusal case must still pass with the default flag. The sole Apple owner runs
these after the first original-framework gate; source tests alone do not qualify
the actual code view or a native save.

## Source paths for implementation and review

All Swift paths below are in `davidpovarsky/anytype-swift` at the audited Swift pin.

- `Anytype/Sources/Models/Documents/Parsers/AttributedTextConverter.swift`
- `Anytype/Sources/Models/Documents/Managed/ManagedAnyDocument.swift`
- `Anytype/Sources/Models/Documents/Managed/ManagedAnyInlineCodec.swift`
- `Anytype/Sources/Models/Documents/Managed/ManagedAnyEditorOperations.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockActionHandler.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Code/CodeBlockViewModel.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Code/CodeBlockView.swift`
- `Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/File/File/BlockFileViewModel.swift`
- `Anytype/Sources/ServiceLayer/Block/File/FileActionsService.swift`
- `Anytype/Sources/ServiceLayer/Object/Details/DetailsServiceProtocol.swift`
- `Modules/Services/Sources/Services/TextService/TextServiceProtocol.swift`
- `Modules/Services/Sources/Services/BlockService/BlockServiceProtocol.swift`
- `Modules/Services/Sources/Services/BlockTableService/BlockTableService.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralDocumentStore.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyStructuralEditorContract.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyNativeBlockCreator.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyEditorDocumentStore.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyManagedDocumentTransport.swift`
- `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyNativeComputedRelationStore.swift`
- `Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/ManagedDocumentsOfflineQueue.swift`

All native paths below are relative to the audited native repository pin.

- `any/internal/api/blocks.go`
- `any/internal/editor/api.go`
- `any/internal/editor/blocks.go`
- `any/internal/editor/pinkha_patch.go`
- `any/internal/editor/links.go`
- `any/internal/editor/structural_keyboard.go`
- `any/internal/markdown/convert.go`
- `any/internal/server/handlers_managed_document_bound.go`
- `any/internal/server/handlers_unified_documents.go`
- `any/internal/server/handlers_pinkha_structural.go`
- `any/internal/server/handlers_files.go`
- `any/internal/server/handlers_properties.go`

## Acceptance and authority limits

A signed local native mutation receipt is not a remote-device ACK. Local
source adoption remains `durableLocalReadback` and cannot be upgraded to a signed
new change or remote convergence. Historical native proof and current display
state are separate. Native response/snapshot bytes contain host-local metadata
such as `_addSeq`; they are not canonical cross-peer hashes or transferable CAS
tokens. Stable cross-peer proof uses the actual signed change identity and intent
fingerprint, with current scoped reads performed on the receiving owner.

The genuine renderer/framework gate, actual UI toolbar/selection behavior,
code-row native roundtrip, three-application editor switching and unsaved-draft
handoff remain separate acceptance criteria. Preserve each failure receipt and
retained original intention. Do not automatically rebase, retry an unknown write,
or discard a later draft merely to make a close or editor switch complete.
