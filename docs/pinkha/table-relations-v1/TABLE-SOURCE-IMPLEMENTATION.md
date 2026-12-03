# Complete table source v1: native implementation A

This source implements only `pinkha-complete-table-source-v1` from the approved A+C proposal at a144902a7d2e60b03ff28d22167898381a5ec09f. It does not implement relation scope C or the required original Heart topology editor B. Source availability is distinct from native Apple, UIKit and application acceptance.

## Writable form and exact bytes

The sole operation is `replace-source` on an existing active same-object `table` leaf. Both `SourceMarkdown` and `ReplacementMarkdown` must classify as exactly one table block using the original ANY `markdown.Split` and `markdown.ParseBlock` recognizers. Those recognizers accept a leading pipe and consume until a blank line. This is expressly not a cell or rectangular row grammar.

The small `markdown.ValidateStructuralTableSource` function only invokes those original recognizers. The bound server supplies it through the new non-JSON `space.StructuralEditorTableSourceValidator` argument. No mutable validator registration, parser fallback, new canonical table model or caller-supplied authority is introduced. Native capture and unappended preflight require a non-nil compiled validator.

Although original Split may normalize line terminators for classification, the operation writes the caller's exact bounded UTF-8 replacement string. It never stores Split output, rendered Markdown, a normalized Unicode string, or a recreated table. The original text must equal the captured native source byte for byte. Both raw and anyenc-encoded text retain the original 65,536-byte bound.

No existing child topology can be flattened. The target must be a leaf. A protected quote/effect ancestor, protected origin lineage, active binding target or reserved semantic-marker source refuses the operation. The same marker restrictions apply to the replacement. Unknown style, nav, type metadata and every unrelated canonical field remain exact.

## Existing engine and immutable operation

The new `CompleteTableOperation` is bound to the original native Group, exact projection/frontier and destination Store/account/Space/object/operation identity. Capture uses the original complete snapshot read, ACL and native position fences; it derives a whole-row guard including every captured field's bytes, presence and writer plus StateWriter.

Prepare/commit/status use the existing Store migration lock and the original complete Group worker. Only a new closed admission pair is added:

- Journal contract: `pinkha-complete-table-source-journal-v1`.
- Journal grammar and actual signed editor payload grammar: `pinkha-structural-editor-v2`.
- Original operation key, collection, unique reservation and first-envelope durability are unchanged.

The existing journal Intent field retains canonical bounded table input. Old entries still omit Intent and retain their original encoding. Old complete, rich and quote routes cannot adopt a table reservation, and a table route cannot adopt those entries or a different table intention under the same operation ID.

Before a first reservation or unappended native commit, the table preflight reconstructs the expected one-text-write Group from the current complete native window and compares it with the actual decoded signed Group. It invokes the original future-history limits, whole complete fold, binding agreement and source-v1 final witness. The native future projection must preserve every non-target field, lineage field and writer, all other rows, and the entire protected Effects list.

Exact stored replay verifies and returns the original CID/raw/payload before current reconstruction or parser invocation. Status-first recovery and explicit same-input prepare-resume preserve the original uncertainty model. No error is interpreted as authoritative absence; stale CAS, revocation or a changed definition can refuse an unreserved operation.

## Transport and capability boundary

The original bound account/run/Space gate, strict structural JSON decoder, HTTP byte bounds and response envelope remain authoritative. The four POST routes are `complete-table/capture`, `complete-table/prepare`, `complete-table/commit` and `complete-table/status` below the existing structural prefix. There is no new read route. The original complete Window continues to retain native Type, RawText and CanonicalContent.

The result is `Contract` plus the original non-null `Record`. Proposal contains the exact capture Request, table Input, existing target FocusID, momentary writer-check observation and false lease flag. There is no invented caret position or FocusBirth.

Capabilities name only `any-markdown-table-v1` and `replace-source`. Cell editing, row/column editing, Heart topology editing, runtime qualification and activation remain false. All original native envelope/history/journal/intent/Group budgets remain unchanged, including the stricter source-v1 2,048-node final witness. Individual maximum fields do not imply the whole request fits.

## Focused verification

Only the four new table selectors are selected: closed HTTP/original parser, native intent/guards, original shared journal isolation, and genuine creation-v2/source-v1 Store lifecycle. The actual Store selector checks exact CRLF/NFD Markdown bytes, unchanged opaque fields, caller Group tampering refusal, cold status and replay with no parser recapture, stale original CAS, cross-contract collision and the original generic postactivation fence.

Every actual attempt is retained. The initial test command stopped before compilation because the sparse child lacked unchanged Heart/sync workspace directories. The corrected test workspace reuses their already materialized original d143 directories after checking identical subtree identities and clean tracked files; no dependency tree or cache was copied. Final result pins are recorded in the source packet, not inferred from this guide.

Actual focused outcome: the parser, native guard and journal selectors passed in tests-r2. That invocation retained an overall failure because the new Store test used the wrong legacy outer DTO. A one-line test-only correction added the original complete-window wrapper. The following R3 controller had a literal-substitution syntax error before any Go/test invocation; it is retained. Tests-r4 selected only the new Store selector and passed with exit 0. Both authority subcases passed. No previous successful cohort was rerun and no production code changed between these runs.
