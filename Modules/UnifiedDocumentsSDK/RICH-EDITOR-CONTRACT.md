# Unified Documents SDK 0.1.3 candidate — original rich editor contract

Owner: PRO-02. Consumers: Notebook/PRO-01, Pinkha and Otzaria/PRO-03.
This is an additive contract candidate over SDK 0.1.2 and reference schema 1.
It does not change the existing complete-window-v1 contract, the logical document
identity, the native group grammar or the source/annotation identifier contract.
Implementation and runtime qualification are separate. Do not enable a production
writer from this document or from a source commit alone.

## Native interface

The exact DATA contract is [Contracts/complete-rich-v1.json](Contracts/complete-rich-v1.json).
Its original frozen bytes are 11,901 bytes, SHA-256
`dfdd4b2b9f342f761606c95863df8b1a2d24734979bd36d245a24934526f02a8`.
The native contract identifier is `pinkha-structural-editor-complete-rich-v1`.

The unchanged r1 DATA has an explicit [R2 guard addendum](Contracts/complete-rich-v1-addendum-r2.json)
(2,056 bytes, SHA-256 `637f462b83e994612453d81b68fc96e678986cd9a686bdd66236ebc570ed31b8`).
When a rich style operation creates a previously absent field, original v2 requires
its per-field guard form: every captured field and StateWriter remain compared,
with an explicit absent-field comparison for the new key. This form makes no exact
row-cardinality claim and retains concurrent unknown fields through the original
field-only reducer. Whole guards remain required for their existing operations;
old modes, CAS/frontier checks, journal worker and reducer are unchanged. The
native implementation and actual Store tests must independently qualify this form.
The source base is native `884f17a5450f3d2a384a9572fafb6a0f2a36ad61`;
the Swift base is `2985edb9b1a9fbea6077b1eea0bf6236c9331fa8`.

The existing authenticated bound object endpoint adds
`structural/complete-rich/{capture,prepare,commit,status}`. The account, network,
Space, object, current owner and ACL checks are unchanged. Capture does not append.
It constructs the original native v2 Group with native guards, positions and birth
identifiers. The client retains that exact proposal in the existing protected
journal before prepare. Commit and status use the retained input, never a fresh
capture, projection, operation ID or CAS token. A durable native record is checked
before any initial-candidate preflight; a committed retry or status request must
not reconstruct a new Group against the advanced current document.

| Operation | Exact effect | Preservation boundary |
|---|---|---|
| `set-inline` | One scalar-safe splice of the original raw inline Markdown source | Exact old source, unchanged prefix/suffix; no normalization; reserved semantic-marker-bearing source/replacement is refused |
| `set-style` | Explicit block type and/or known scalar style patch | Unknown style/row fields retained; null removes only an explicitly named known key; incompatible old type keys must be explicitly removed |
| `insert` | One native birth before/after or as first/last child of an existing target | Native allocates IDs and positions; no inherited revision token |
| `move` | Move an existing subtree within the same document | Only the selected root's parent/position changes; cycles and protected descendants refuse |
| `remove` | Remove one existing leaf | Children, the final active block and protected quote/anchor lineage refuse; no cascade |

Supported native block types are paragraph, heading, list item, checklist item,
quote, code and divider. Divider conversion requires empty text and no children.
This operation whitelist is not a claim that a particular renderer can edit every
native value. An editor's usable commands are the intersection of its projection,
the native operation contract and current runtime qualification.

## Coordinate systems and source identity

`SourceStartUTF16` and `SourceLengthUTF16` address the RAW SOURCE represented by
`SourceInlineMarkdown`. They are not UIKit selection offsets. Markdown delimiters,
links and escaped text make source and displayed offsets different. Both source
range endpoints must be Unicode scalar boundaries. Exact UTF-8 spelling is retained,
including distinct NFC/NFD spellings and Hebrew marks.

Original editor selection events report displayed text UTF-16 ranges and marked
composition ranges. A host must not submit those numbers as a raw-source splice
without a proven original conversion. IME composition is observation, not a saved
native operation. The current rich-v1 operation does not grant creation or rewriting
of reserved Torah semantic markers. Existing TorahAnnotationEnvelope,
annotationUUID/ckRecordId, backend/work/locator identifiers and quote effects remain
under their original contracts; titles, filenames and computed ledger keys are not
substitutes for an original source ID.

## One native owner and one journal

The Swift integration borrows the existing AnyManagedWorkspaceService/application
session and AnyStructuralIntentJournal through the original scoped structural
document owner. It creates no Go engine, account, second store or independent outbox.
Only one unresolved operation may own a document. An unknown reply remains retained
for the original status path. Closing or switching an editor fences new actions,
drains an admitted operation and retains its draft and exact request.

The journal's new rich kind and proposal role distinguish this contract from the
old complete-window and keyboard routes. The native operation key remains the
original `structural-editor-group-v2/<OperationID>`. A changed contract, binding,
operation, Group or comparison under the same ID refuses. Old journal serialization
does not acquire a new field. Native ACK, current readback, provisional conflict
outcome and observed remote delivery retain their distinct meanings.

## Original editor host interaction

The original `EditorPage` renderer receives an additive host selection callback and
keyboard accessory configuration. Selection carries the exact unified reference,
actual owner generation, native block IDs and displayed/marked UTF-16 ranges.
It is read-only observation. Late defocus from another row and retired-owner events
must not clear or publish a current selection.

Toolbar configuration may hide the existing accessory or disable a closed set of
existing commands. It removes both controls and dispatch; it cannot add native
capability. The default preserves the original behavior. The regular original app
editor, managed original editor and separate PinkhaAnyUI renderer remain distinct.
The separate renderer is not substituted for the original editor.

## Capability and acceptance gates

The bound capability response adds exactly `completeRichContract`,
`completeRichOperations`, `completeRichServiceAvailable`,
`completeRichRuntimeQualified`, `completeRichActivated`, and
`completeRichSemanticMarkerEditing`. Missing, unknown or unqualified declarations
refuse explicitly. Interface availability is not runtime qualification. All current
native production/activation flags remain false during implementation.

Tables, structural attachment insertion and relation editing are outside this first
operation enum and still require subsequent original-service integration. Existing
managed asset reads are reusable, but the old fresh-attach route refuses a document
with structural controls. Unsupported rows, formats, Hanlin payloads, properties,
metadata and relationships must remain exact; an unsupported placeholder does not
count as rich read-only rendering or editing.

New checks target the new operation DATA, actual native Store/journal lifecycle,
same-ID collisions, malformed/stale/foreign inputs, cold recovery, source Unicode,
protected lineage and the additive original UI callbacks. Unchanged accepted
Notebook49/native37 and earlier network/asset cohorts are reused only within their
original source and behavior boundaries. Apple artifact, original UIKit behavior,
macOS/iOS and three-application acceptance remain explicit later gates.

PRO-03 owns final three-app integration and release. PRO-01 owns Notebook and
NotesSyncKit; PRO-03 owns Otzaria and Annotation Exchange. Neither consumer's source
is edited by this lane. Production adoption and real-user migration remain separate
from the isolated managed experiment and require the appropriate acceptance.

## Additive typed read, SDK 0.1.4

`complete-rich/read` uses the explicit rich-read and style contracts, distinct
from rich mutation and the unchanged complete paragraph reader. The frozen wire
is `Contracts/complete-rich-read-v1.json`. Native performs one original complete
read and projects only that returned immutable canonical snapshot through the
original bounded anyenc parser. Swift reuses the original complete Window decoder
and never implements another anyenc engine. Exact row cardinality/order and native
ID/type/content-hash joins are mandatory; unsupported styles are null as a whole.
An absent supported style is `{}`; an empty Styles vector is `[]`, never null.

Read availability is independently declared. It grants no mutation qualification.
Hosts keep one original Store borrow across rich commit/status and typed read,
compare the complete original editor snapshot with `requireSameWindow`, then
verify operation-specific exact content/style/position/birth/removal. A stale join
does not discard historical signed evidence or trigger a second capture.

The explicit DEBUG rich fixture has its own SPI and compiler option. Ordinary
`connect`, complete keyboard phases, journal validation, native current-writer
checks and all production capability flags retain their prior requirements.
