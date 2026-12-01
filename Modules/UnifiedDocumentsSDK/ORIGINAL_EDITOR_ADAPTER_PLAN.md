# Original Anytype renderer: managed-provider integration plan

Status: read-only architecture audit and proposed implementation path, 2026-12-01.
This document does not claim a mounted original-editor integration or new native
rich-operation acceptance. Native-editor implementation belongs to the PRO-02
native-editor lane; PRO-03 owns consumer mounting and final product acceptance.

## Source closure checked

- Current combined source: `fab3f66c778a72e8c3a5264ecc7b899468c02859`.
- Current base: `c94c5db54b8582e91c681d555d23ba899fbb2921`.
- Historical prepared-session reference: `e973cc7432419778f0342624a3b7052055fd270d`.

The combined source has no differences from c94 under
`Anytype/Sources/PresentationLayer/TextEditor`, `Anytype/Sources/Models/Documents`
or `Anytype/Sources/ServiceLayer/Block`. The original renderer remains in this
current tree. Its assembly still obtains `openedDocumentProvider` from the
global container and constructs services through existing defaults.

| Source, relative to `Anytype/Sources` | Current c94 / combined tree | Historical e973 |
| --- | --- | --- |
| `PresentationLayer/TextEditor/EditorPage/EditorPageController.swift` | Original controller retained | Retained, different revision |
| `PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/TextBlockContentView.swift` | Original text renderer retained | Retained, different revision |
| `PresentationLayer/TextEditor/BlocksViews/Blocks/SimpleTable/Block/SimpleTableBlockView.swift` | Original table renderer retained | Retained |
| `PresentationLayer/TextEditor/EditorPage/Models/BlockViewModelBuilder.swift` | Original rich-block builder retained | Builder has injected service dependencies |
| `PresentationLayer/TextEditor/Assembly/Page/EditorPageModuleAssembly.swift` | Global-provider assembly; blob `5ca6c96dc010a46e08032c33bdaf3d918e0a82a6` | Prepared-session overload; blob `0694107cbe95146b818b2139e6bc6df8d6ac5ad5` |
| `PresentationLayer/TextEditor/Assembly/Page/PreparedEditorPageDocument.swift` | Blob `37ff035f30c0b2f17c2ce75b4c7a7f1acbbb78a2` | Identical blob |
| `Models/Documents/Document/BaseDocumentProtocol.swift` | Blob `ebd88df90a7355661c1adaa92000853df0410f9f` | Identical blob |
| `PresentationLayer/TextEditor/Assembly/Page/EditorDocumentWriteOwner.swift` | Existing ownership guards; blob `719b02f1ce8e24d672ab448a592286f97ce78559` | Different ownership revision; blob `cb7a7cc99cf5881faaee8764c0ab85a9f94d9b63` |
| `PresentationLayer/TextEditor/Assembly/Page/PreparedEditorPageSession.swift` | Absent | Present |
| `PresentationLayer/TextEditor/Assembly/Page/PreparedEditorPageSessionFactory.swift` | Absent | Present; Heart-specific factory |
| `PresentationLayer/TextEditor/Assembly/Page/EditorPageServiceDependencies.swift` | Absent | Present |

The comparison found 108 differing renderer/document/block paths and 95 differing
ProtobufMessages/Services/native-dependency paths between historical e973 and the
current combined tree. This is evidence of distinct source closures, not a binary
compatibility test. Historical generated invocation sources, service sources and
native dependencies must not be treated as interchangeable with the current Lib.

The smallest coherent starting point is the **current original renderer** with
an additive explicit managed-provider assembly path, using its current Swift
packages, generated messages and native runtime. Use e973 as the design reference
for dependency injection; do not transplant its whole write owner, old factory,
generated ABI or historical Lib into this tree. The existing Heart assembly
behavior and authorization remain intact.

## Current Any-native UI is a separate renderer

`Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeDocumentView.swift` mounts
`AnyNativeEditor`, whose controller uses its own table view, block cells and text
views. The editable legacy projections are paragraph, heading, list item, checklist
item, code and quote, subject to native editability. Its toolbar and structural
keyboard renderer are not `EditorPageController`, `TextBlockContentView` or the
original simple-table renderer. Unsupported blocks are preserved/read-only.

SDK 0.1.2 R12 validates the real native data path. Current Any-native mounting
evidence validates that separate UI. Neither establishes that the historical
`AnytypeOriginalEditor` facade or original rich renderer consumes the shared
managed authority. Full tables, files, relations, selection and toolbar integration
remain explicit renderer/provider work.

## Minimal managed mount binding

Use a distinct managed binding with the complete `UnifiedDocumentReference`
(logical UUID, account, host-provided workspace, Space and native object), the
existing owner's scoped operation provider, and optional proven original
Annotation Exchange provenance. A generic Notebook document must not acquire an
invented annotation UUID merely to satisfy the historical annotation-only facade.

Borrow the current `AnyApplicationSession` / `AnyManagedWorkspaceService` through
the existing presentation owner's scoped operation boundary. Re-enter that
boundary for every asynchronous operation; await all work within it and do not
retain its service in a detached task. The scoped callback is cooperative API
discipline, not a type-enforced nonescaping loan. Preserve final owner/run/Space
checks and drain registration.

Do not start a Heart account, local annotation account, second Any runtime or
second content journal. Original UI types and pure view models can be reused
without granting their default Heart services access to this managed document.

## Prepared-provider seam

The historical source demonstrates two assembly seams:
`buildStateModel(preparedSession:output:showHeader:torahSession:)` and
`buildStateModel(data:preparedDocument:services:output:showHeader:torahSession:)`.
Add an equivalent explicit path to the current renderer, separate from its
existing default assembly. Keep the current original cells, selection model,
cursor/keyboard behavior, markup views, simple-table view and toolbar.

`BaseDocumentProtocol` needs a derived in-memory projection of original Any
object/block observations: info container, details, children, permissions, mode,
open state and change publishers. Implement its existing write-lifetime provider
using the borrowed owner, document and presentation lifetimes. This projection
is an editor model, not another persistent document authority. Preserve native
object/block identifiers and opaque unprojected fields. Unknown content remains
read-only rather than being converted to replacement text.

Supply explicit service dependencies at the following original boundaries:

| Boundary | Exact historical reference path under `Anytype/Sources` |
| --- | --- |
| Assembly services | `PresentationLayer/TextEditor/Assembly/Page/EditorPageServiceDependencies.swift` |
| Rich-block builder | `PresentationLayer/TextEditor/EditorPage/Models/BlockViewModelBuilderDependencies.swift` |
| Table services | `PresentationLayer/TextEditor/BlocksViews/Blocks/SimpleTable/SimpleTableServiceDependencies.swift` |
| Page model, account/participant projections | `PresentationLayer/TextEditor/EditorPage/EditorPageViewModelDependencies.swift` |
| Block action service | `ServiceLayer/Block/BlockActionHandler/BlockActionService/BlockActionServiceDependencies.swift` |
| Block action handler | `ServiceLayer/Block/BlockActionHandler/BlockActionHandlerDependencies.swift` |
| Keyboard handler | `ServiceLayer/Block/BlockActionHandler/KeyboardActionHandler/KeyboardActionHandlerDependencies.swift` |

The service protocols themselves are original, including
`Modules/Services/Sources/Services/TextService/TextServiceProtocol.swift` and
`Modules/Services/Sources/Services/BlockService/BlockServiceProtocol.swift`.
Text services cover text/style/split/merge/check state/icon; block services cover
creation, deletion, duplication, moves, fields, markup and links. Implement only
operations whose original Any primitive, projection and lossless CAS behavior
are qualified. Disable unsupported actions before dispatch and return explicit
unsupported results if invoked programmatically.

Historical `PreparedEditorPageSessionFactory` is not a ready Any provider: it
obtains the global document provider, requires concrete `BaseDocument`, performs
original object-open, and uses original account/participant event guards.
`BaseDocument` itself owns Heart services. Do not cast an Any document into it or
manufacture its account/selected-Space identity.

Historical document-owned text/block/table wrappers illustrate tracked writes.
Some other wrappers bind concrete original implementations; for example
`ServiceLayer/Block/File/DocumentOwnedFileActionsService.swift` requires original
`FileActionsService`. Introduce a separately qualified Any binding where needed,
preserving original private staging and permission guards. Do not bypass them
with nil source bindings or weaken their concrete-original checks.

An Any adapter must validate the current native lease and ACL at its real
dispatch boundary, while its editor write owner tracks and drains the operation.
The original RPC task-local binding alone does not authorize HTTP. Likewise,
`InvocationMesagesHandlerProtocol` handles logs/events/assertions; generated
invocations directly call Lib. It is not an RPC redirection seam.

Child navigation, templates, media, relations, history and account controls must
remain within the same backend-specific provider and scope. No fallback from an
Any-backed page to the global Heart provider is allowed.

## Native operation map and remaining work

| Original editor need | Existing current Any boundary | Integration status / limit |
| --- | --- | --- |
| Read object, blocks and Markdown | `AnyEditorDocumentStore.read`, SDK `read` and `editorProjection` | Actual native path exists; original `BaseDocumentProtocol` projection/provider is not implemented. |
| Edit one text field | `AnyEditorDocumentStore.prepareTextEdit/apply`, SDK `prepareTextEdit/apply/reconcileTextEdit` | Native CAS and signed ACK accepted; map original rich text only when exact and lossless. |
| Writing direction/alignment | `AnyEditorDocumentStore.prepareWritingStyle` | Field-specific native path exists; original toolbar adapter still required. |
| Name, description, icon, tags, trash/restore, history | SDK and `AnyManagedWorkspaceLifecycle.swift` | These finite operations exist; they do not implement every original Details/Properties/History service action. |
| Image/PDF/file bytes | Original managed asset service and SDK asset APIs | Exact byte storage/readback exists; original media/file cell, staging, preview and attachment-block adapters remain required. |
| New native blocks | `AnyNativeBlockCreator.ensureBlock` and its original journal | Existing primitive, not a complete original block-action service or all rich editor mutations. |
| Structural keyboard and inverse | `AnyStructuralDocumentStore`, `AnyStructuralKeyboardInput` | Explicit structural contract/activation/projection and journal; not automatically equivalent to every original split/merge/table action. |
| Tables, arbitrary style fields, object relations, links and complex subtrees | Original Any schemas/services and existing guarded import/claim paths | Need per-operation adapter and capability qualification. SDK 0.1.2 does not advertise a generic rich-object rewrite. |
| Hanlin data | Original Hanlin contracts and opaque payloads | Preserve original data; no promise that current managed mount renders every MiniApp. |
| Nonterminal full rich draft checkpoint/import | No qualified generic managed/original bridge | Historical complete native capture is terminal; MiniApps context capture is narrower. Do not describe committed reads as an unsaved rich checkpoint. |

`AnyHeartInlineConversion.swift` is a bounded conversion with explicit refusals
(including unsupported underline/color/object-mention semantics), not a universal
bidirectional renderer codec. `AnyHeartNativeContentComposition.swift` is migration
planning with `permitsWholeSourceAdmission: false`. Reuse verified codecs only
where exact; do not import a replicated shadow document to mount the renderer.

## Ownership and next acceptance

The native-editor owner adds the current-source prepared factory, original renderer
mount and its explicit adapters in an isolated branch. SDK/native owners provide
existing scope, CAS, journal and primitive contracts. PRO-03 supplies consumer
routing and real original Annotation Exchange provenance where applicable.

Acceptance must show the actual original renderer editing the same native object
through the borrowed owner, with supported rich actions and read-only preservation
for unsupported content, plus account change/ACL/reopen behavior. Existing accepted
SDK/native/component tests are reused when their inputs are unchanged. This
documentation-only audit starts no Apple build and adds no acceptance claim.
