# Complete rich native contract, first tranche

This additive source contract is `pinkha-structural-editor-complete-rich-v1`. Its base is native commit `884f17a5450f3d2a384a9572fafb6a0f2a36ad61`. Existing `complete-window-v1`, its paragraph/quote keyboard operations, the original SDK sources, and the retained native884 Linux/test artifacts remain separate historical inputs. This source does not activate production editing or qualify an Apple library, UIKit, or three applications.

## One original mutation path

The new optional Space service calls the same Store and `LockMigration`, private journal collection and `structural-editor-group-v2/<OperationID>` key, native Object, signed first envelope, prepare/commit/status worker, current writer/ACL fences, complete reducer, and full future-window bounds. The new journal admission is `pinkha-structural-editor-complete-rich-journal-v1`; native payload grammar remains the original `pinkha-structural-editor-v2`.

An optional `intent` field retains the canonical closed rich operation on that same journal row. Its complete hash participates in the immutable fingerprint and exact record comparison. Every old admission requires the field to be absent, so old journal serialization is unchanged. Reusing an operation ID with another operation, binding, route contract, payload, or captured comparisons refuses. No second store, outbox, dispatch loop, or native engine is introduced.

At capture and unappended native preflight, the native implementation reconstructs the original Group from the full verified window and closed operation. Native state supplies guards, positions and birth fields. Guards retain every captured field byte/writer and the original state writer. A write to a previously absent field adds an explicit absent comparison and uses the original per-field guard form (`Whole=false`), because `Whole=true` requires exactly the existing field set. Every other guard remains whole. The additive per-field form preserves unknown concurrent leaves and refuses a competing writer of the same absent field; it is not a row-cardinality assertion. The expected projection/frontier comparisons and exact Group reconstruction remain mandatory. This narrow clarification is recorded in the source contract addendum `637f462b83e994612453d81b68fc96e678986cd9a686bdd66236ebc570ed31b8`; the original complete-window guard/reducer behavior is unchanged. The original deterministic allocator and rooted, acyclic, unique-sibling-order materializer still validate results. Stored commit/status replay first joins the durable original intent/envelope and returns its original status. It does not reconstruct a new Group or refresh CAS against the advanced document.

## Exact operation DATA

All JSON struct fields are required and case-sensitive. Unknown/duplicate keys and omitted null variant fields are refused by the original structural HTTP decoder. `Operation` has `Kind`, `Inline`, `Style`, `Insert`, `Move`, `Remove`; exactly one payload is non-null and matches Kind.

| Kind | Non-null payload | Fields |
| --- | --- | --- |
| `set-inline` | `Inline` | `BlockID`, `SourceInlineMarkdown`, `SourceStartUTF16`, `SourceLengthUTF16`, `ReplacementInlineMarkdown` |
| `set-style` | `Style` | `BlockID`, `Type` (null retains type), `Patch` (non-null object) |
| `insert` | `Insert` | `TargetID`, `Placement`, `Type`, `InlineMarkdown`, `Style` (non-null object, no null values) |
| `move` | `Move` | `BlockID`, `TargetID`, `Placement` |
| `remove` | `Remove` | `BlockID` |

Allowed types are `paragraph`, `heading`, `list_item`, `check_list_item`, `quote`, `code`, and `divider`. Placements are `before`, `after`, `first-child`, `last-child`, relative to an existing active block of the same object. New IDs derive from the actual signed envelope. Move preserves the selected subtree and rejects cycles or protected descendants. Remove is leaf-only and refuses the final active block: the target-based insert schema has no implicit root sentinel. Divider conversion requires empty text and no children; it cannot discard content.

The authoritative inline representation is the exact `editor_blocks.text` string, as defined in the original `any/internal/editor/blocks.go`. The original `structural_editor_inline.go` is a read-only display/semantic parser, not a formatter. Source offsets are **raw source UTF-16**, not display/selection coordinates. Capture requires byte-exact original source. The native splice preserves exact prefix and suffix with scalar-safe boundaries, including distinct NFC/NFD spellings. It never re-renders display text. Existing and resulting non-code source must be editable under the original bounded parser. Unsupported markup refuses. Code text remains literal.

This first tranche refuses inline edits or insertion containing the reserved `pinkha-anchor:` scheme, including existing marked blocks and case variants. It cannot create or rewrite a semantic marker. Type changes, moves and removals cannot drop marker bindings. Ordinary bold, italic, strikethrough, single-backtick inline code, and supported HTTP(S) links use their original source spelling.

Known style keys are `level` (integer 1–6, heading), `ordered` (boolean, list item), `number` (integer 1–2147483647, list item), `checked` (boolean, checklist), `lang` (UTF-8 string, at most 64 bytes, no NUL, code), `pinkhaWritingDirection` (`natural`, `leftToRight`, `rightToLeft`), `pinkhaTextAlignment` (`natural`, `left`, `center`, `right`, `justified`), and `pinkhaAlignmentWasExplicit` (boolean). A patch null removes only that known scalar leaf. Type conversion requires explicit null removal of incompatible old known keys; there is no implicit style cleanup. Known scalar style keys cannot be object subtrees, including when a different key is patched. Unknown cells, metadata and nested style values under unknown keys remain unchanged.

Quote-owned rows are identified from original full effects and lineage, not their type string. They admit only inline body edit in this tranche. Type/style/move/remove refuse; moving an ancestor carrying a protected quote or semantic target refuses. Original effects, source bytes, origins, birth IDs, lifecycle writers and every other quote cell remain exact. Existing complete-window quote-aware operations remain available under their unchanged contract.

## Transport and capability boundary

The four POST routes are the original bound structural prefix plus `/complete-rich/capture`, `/prepare`, `/commit`, `/status`. Authentication, account/run/Space/Object admission, strict JSON and outer ACK envelope stay original. Capture returns the exact owned request plus `Input {Contract, Operation, Input:<original service-v2 GroupInput>}`, `FocusID`, nullable `FocusBirth`, and the original capture writer booleans. There is no `FocusUTF16` or invented caret position. Prepare/commit/status consume the exact retained Input and return `{Contract, Record:<original group receipt>}`. A record ACK is not a current projection claim.

The only new emitted capability keys are `completeRichContract`, `completeRichOperations`, `completeRichServiceAvailable`, `completeRichRuntimeQualified`, `completeRichActivated`, and `completeRichSemanticMarkerEditing`. Availability reflects the optional native interface; the other three booleans remain false. All six existing qualification/activation flags remain false. Tables, attachment insertion, and relations are scope limitations, not additional emitted capability keys. They require later explicit operations.

## Focused validation scope

Seven new test selectors cover raw-splice/style DATA; the original reducer’s absent-field collision and concurrent unknown-field preservation; absent style-object and supported parent-shape edges; actual native preflight tamper/owner/cancellation/protected-lineage checks; same-journal collision and cold persistence; actual ANY Store rich lifecycle for both managed root authorities; and strict HTTP shape. These reuse original fixtures and workers. The original broad acceptance cohorts are not rerun. Test receipts and any failures are retained separately; this guide itself makes no test-pass claim.
