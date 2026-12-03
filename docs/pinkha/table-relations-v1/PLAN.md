# Native table-source and relation-value contract freeze

State: **FROZEN_DESIGN_ONLY_NOT_IMPLEMENTATION_OR_RUNTIME**. Base: native `d14367babfb594c3c2a806661491ecb85088e296`; its production source is the reviewed `505c5721778d9d5d107ae0a6de6c13533c9240e2` structural managed-assets implementation. This document freezes the root-approved A and C scope before production edits. A and C will have separate implementation commits and focused actual test receipts.

The exact case-sensitive wire fields, closed objects, routes, bounds and capability keys are in `proposal.json`. The intended original and additive native seams are in `native-paths.json`.

## A — one original ANY table-source replacement

The contract is `pinkha-complete-table-source-v1`. The only operation is:

```json
{
  "Kind": "replace-source",
  "BlockID": "existing-native-table-block",
  "SourceMarkdown": "the exact current text bytes",
  "ReplacementMarkdown": "the explicit replacement source bytes"
}
```

Four POST roles live beneath the existing bound structural route: `complete-table/capture`, `prepare`, `commit` and `status`. Capture has the same actual object/epoch/operation/projection/frontier fields as rich capture. It returns the original native Group inside an outer `TableInput` with the complete immutable operation. Prepare, commit and status all consume that same complete input. The result wraps the original `StructuralEditorGroupReceipt`; focus is only the unchanged block ID, with no invented caret offset or birth ID.

The target must be an active, unprotected, marker-free native table leaf in the same actual object. Source bytes must equal the current native text. The Group guards every captured field and writer, but writes only the already-present text field. Type, style, navigation, unknown fields, identity/origin/birth, protected quote/effect lineage and all other rows remain unchanged. The existing rich/complete shape predicates are not widened.

The original ANY parser is deliberately narrow: `markdown.Split` recognizes a leading-pipe block through the next blank line; `ParseBlock` classifies it as `table`. It does not provide a cell grammar or prove a rectangular grid. The new binding calls those exact original functions for classification, then writes the caller's explicit replacement bytes verbatim. It never writes `Split`, `Join` or `RenderBlock` output. CRLF, escapes, spacing and untouched source spelling are therefore not normalized.

Because this parser belongs to the ANY module above the SDK, the native service takes a required compiled in-process `StructuralEditorTableSourceValidator`. The original ANY handler supplies it. It is not a JSON option, a validation boolean, a mutable registry, or a new parser. The SDK continues to own the current canonical before-state, same-object guard, exact native Group reconstruction, current writer and immutable journal. A nil validator refuses. The callback runs for initial/current admission; an already stored exact record is reconciled before any attempt to recapture advanced state.

There is no new table read DTO. The original complete-window read already retains the table's type, raw text and canonical content. Its schema and `Editable` flags remain unchanged. The new capability names advertise only `any-markdown-table-v1` / `replace-source`; cell editing, row/column editing and Heart topology editing remain false. A successful capture is not a lease or UIKit acceptance.

## B — original Heart topology remains required and incomplete

The Heart table is a root with ordered column and row layouts plus original column, row and cell nodes. Its cell identity comes from the original row/column IDs. It must remain in its original owner/SmartBlock model. A does not flatten it to Markdown, construct a parallel canonical table, generate substitute source IDs or claim it is writable.

The existing `heart/core/block/editor/table` commands and `cache.DoStateCtx` adapter remain the required next bridge. That bridge must capture the actual owner/session/revision and full canonical/protobuf footprint, then prove the original command's declared changes. `NewTable` and `Normalize` can alter malformed topology, while the Markdown importer creates new IDs and can discard non-text cell content; neither is a lossless read/write adapter by itself. Unsupported shapes remain preserved and read-only or require the compatible original editor. Root and the original-UIKit lane own that separate work.

## C — one existing synced relation-property value

The contract is `pinkha-structural-relation-value-v1`. Its only operation is:

```json
{
  "Kind": "set-relation-values",
  "OwnerID": "the actual current type-or-collection owner",
  "PropertyID": "an existing synced relation-property ID",
  "Values": ["any://target-object-id"]
}
```

`Values` is always an array. `[]` explicitly sets an empty array; it does not unset the field. Order and duplicates are retained. The first slice cannot create targets, definitions, types or memberships, change source identity, write account/local values, or generate reverse links. The original descriptor's bare in-Space URI/cardinality rules are preserved. Neither target existence nor `targetTypes` membership is established by that original validator, and no graph-wide atomicity is promised.

The four POST roles are `relation-value/capture`, `prepare`, `commit` and `status` beneath the original bound structural prefix. Native capture returns a complete `RelationInput`: original binding/root/epoch/seed/projection/frontier, the exact operation, and a native comparison object. The comparison contains the full current objects-row SHA, actual owner kind, the complete native `PropertyDef` JSON and SHA, all locked dynamic definition heads, and the selected old field's presence/canonical bytes. Absence is explicit (`ValuePresent=false`, `ValueCanonical=null`); null is not an unset operation. These bytes are comparison data and remain opaque to consumers.

Use the original `lockLocalWrite` / `preloadNativeDefinitions` / `lockPreparedNativeObjects` order. Dependencies are loaded before multi-tree locking. Under that same lock set, the original `NativeObjectPolicy` checks current membership and owner; current definitions and the complete structural window are captured, then exact heads/row/definition/value comparisons are enforced before first reservation or unappended commit. No generic property API is called recursively under a held tree lock. The ordinary `SetConditional` post-activation fence remains intact.

The descriptor semantics stay at the existing ANY layer, through a required compiled in-process `StructuralRelationValueValidator`. The SDK obtains the actual current selected definition, rather than trusting a caller-supplied replacement definition. The callback is pure and performs no lookups or mutation. It calls the original descriptor definition/value checks with their expected `fastjson` representation. This representation matters: `validateDescriptorValues` intentionally skips a plain Go `[]string`; merely passing that slice would silently omit the intended descriptor validation.

The signed payload remains exactly one original non-upsert `objects` row and one `OpSet` at `owner.property`, with the original registry's data version and `BeforeUpdate` validation. Its new **journal admission grammar** is the relation contract; that label must not be substituted for the original objects payload data version. The closed prepared relation guard is separate from the asset-only mode and never becomes a generic dataset override.

The original structural history sees the signed objects change as a genuine foreign node (`Editor=nil`). The original future full-window fold, source-v1 final witness, protected editor/quote/effect preservation, signed identity/root and final current ACL remain mandatory. Every other property is preserved by the original path-specific reducer.

Reads remain the original property/catalog/native snapshot APIs. They retain unknown/orphan values, independently of this one new write capability. Capture's native comparison is not a new canonical property store or reader authority. A returned `stored` record proves the exact signed append exists; it does not promise the property still has that value after later writes, current definition support, target liveness or cross-object finality.

## Shared immutable recovery and limits

Both contracts use the same original `Store.LockMigration`, journal generation, operation key, unique first reservation, worker, signed record, status and durability barrier. Only two closed contract/grammar allowlist pairs are added. Same-ID/different-contract or changed-intent reuse is a collision. Old complete/rich/asset contracts and encodings remain unchanged.

On retained replay/status, load and verify the exact durable intent/payload first. Do not generate a new Group, source comparison, operation ID or CAS from current state. After ambiguous prepare, status comes first; explicit `resumePrepare` can resubmit only the retained identical input. No generic error is interpreted as proof of absence. A never-reserved stale/revoked/definition-changed input can refuse; an existing record always reconciles its original CID/raw/payload. The existing four states remain `prepared`, `stored`, `obsolete` and `outcome-pending`; no absent success state is introduced.

Preserve the original 64 KiB native value, 256 KiB intent/Group, 1 MiB HTTP/raw/encoded/decoded envelope, 4 MiB complete journal row and 8 MiB history limits. Preserve the 32-parent, 4,352 general-history-node and stricter 2,048 source-v1-node gates. C adds a 64 KiB selected-definition JSON bound for its own closed input. Every complete encoded object is checked independently; no maximum-size field implies admission of the full row. No caller budget overrides exist.

## Focused validation and publication boundary

A will add focused original-parser/wire, native Group/opaque-preservation, and genuine creation-v2/source-v1 Store selectors. C will add original descriptor/wire, closed journal/guard, and genuine Store selectors for owner/definition races, one signed foreign node, unchanged editor/effects/properties, replay and revocation. Existing passing rich/assets cohorts will not be replayed. Every actual failure/output remains retained; only affected selectors run after concrete fixes.

This freeze changes documents only. No native code, test, Apple artifact, Swift/consumer file, dependency graph, producer/profile, remote or runtime admission has changed. The next step is root review of these exact wire and path definitions, then the separately committed A implementation followed by C.
