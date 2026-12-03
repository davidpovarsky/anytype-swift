# Structural managed assets v1

This is an additive source implementation of the frozen structural-managed-assets
proposal on native 7bb1, whose executable base is 7fa. It does not alter the
sealed 7fa rich-read artifact, its Apple producer, or any consumer checkout.
The proposal files in `docs/pinkha/structural-managed-assets-v1` are retained.

## Original storage and separate outcomes

`space.StructuralManagedAssetsService` is an optional interface on the existing
object service. Its Store uses the original `LockMigration`, private journal,
native Object/tree, current ACL, first signed envelope, commit guard and append
worker. There is no new engine, blob store, outbox or operation-key namespace.

An asset append writes the original immutable `managed-asset-v2` record to
`managed_document_assets` on the same root. Its deterministic file ID, metadata,
content hash and content bytes are checked by the original managed asset parser
and `BeforeCreate` handler. The legacy attach route and its structural-control
fence remain unchanged. The original `space.ManagedDocumentAssets` content
reader belongs to the captured **Space** and still rechecks current access and
content hashes on each read.

Appending bytes and inserting an editor reference are two operations with two
operation IDs and two durable records. The original shared operation key is
retained for both; the distinct closed contract/grammar and canonical intent are
included in its immutable fingerprint. An existing ID cannot adopt another
contract or intent. An append receipt never acknowledges a reference, and a
reference removal never deletes the asset. Unreferenced bytes are retained.
There is no cross-dataset atomicity claim.

## Capture, prepare, commit, status

Append capture is metadata-only. It reads the actual original complete window,
checks same-root identity, current writer, full projection hash and exact native
parents, and returns the native deterministic asset ID with the captured Store
binding. It does not reserve an operation or establish signed-envelope capacity.

Prepare receives bytes once, checks the original upload metadata and digest,
constructs the original asset payload, and uses the existing signed append
worker. The exact first signed envelope, payload and immutable append input are
stored in the original prepared row. A foreign asset candidate has `Editor=nil`;
future-history admission uses the original complete reducer and requires the
editor rows and protected quote effects to stay unchanged. Native source-v1's
stricter original final witness is checked before the new reservation and again
at append.

Commit and status recover the original payload from the same journal. Matching
stored history is joined before any fresh CAS reconstruction. They never
re-sign, rebase or regenerate an operation. An unappended stale operation is
obsolete. Current Store ownership and writer/ACL checks remain mandatory.

The small `AppendResult` separates `Record` from `State`. Native presence,
content verification and current admission are explicit observations. Writer
lease, editor-reference creation, projection qualification and global conflict
acceptance remain false. The original transport ACK does not strengthen them.

## Editor references

The three closed operations are `insert-reference`, `move-reference` and
`remove-reference`, with explicit null inactive variants. The native operation
mapper captures the existing same-object block IDs, all field comparisons,
StateWriter, positions and original Group. Insert uses the original birth and
position rules; only the actual candidate CID creates its new block ID. Move
changes only native navigation cells. Removal is restricted to an unprotected
leaf and refuses the last active block. Protected quote/effect/marker lineage,
ancestors, cycles and native membership remain fenced. All opaque fields stay in
the original cells; no renderer decodes or rewrites canonical anyenc.

The new native block type is `managed_asset`. Its `managedAsset` field contains
the closed reference value, while text is empty and style is an empty object at
birth. `file`, `image` and `pdf` are presentation choices with MIME restrictions;
they do not assert that a UI renderer or format decoder has run. Old complete-v1
and rich-v1 operation shapes are unchanged and cannot acquire this operation's
journal record.

## One captured read

Reference read returns the original complete Window plus an ordered References
array (always an array, including when empty). Every row joins native block ID,
type and canonical content SHA. `Supported=true` requires the exact referenced
CID, raw and payload digests, original managed-asset-v2 parser/content digest,
account/Space/object scope and all six metadata fields to match the retained
records from that same locked complete read. The caller's witness is comparison
DATA. There is no second recapture or lookup that could silently mix frontiers.

Unknown, forged, absent or mismatched reference DATA leaves the original Window
unchanged and gives `Supported=false` with a null reference. Invalid root, ACL,
causal history, canonical content or final read fence fails the whole read. A
valid historical asset remains supported when newer frontier nodes exist and
its original record is still in the closure. Typed read grants neither a lease
nor future availability; the original byte reader remains authoritative later.

## Transport and capacity

The nine POST routes are under
`/v1/pinkha/bound/spaces/:spaceId/objects/:objectId/structural/complete-rich/assets`:
`capture`, `prepare`, `commit`, `status`, `reference/capture`,
`reference/prepare`, `reference/commit`, `reference/status`, `reference/read`.
They reuse the original captured bound account/run/Space gate, strict decoder,
response envelope and ACK path.

Only prepare has a binary body. It requires exactly one
`X-Pinkha-Structural-Asset-Input` header containing strict standard base64 of the
complete AppendInput JSON (at most 65,536 encoded bytes), an empty query and
`application/octet-stream`. The body is read with the original declared
`Upload.Size + 1` detection bound and must match the exact size and SHA256.
There is no multipart staging store or new parser.

The original 4 MiB outer upload limit is not a universal structural asset size
promise. Signed raw envelope, encoded payload and decoded payload each retain
1 MiB admission bounds; the original logical history bound is 8 MiB and its
general node ceiling is 4,352. The source-v1 final witness additionally retains
its stricter 2,048-node gate. The full serialized prepared row, including base64
and every retained proof, must fit the original 4 MiB row bound. Prepare reports
actual signed-envelope/payload sizes and explicit capacity checks. Maximum-size
uploads are not universally supported. No original bound was raised.

## Validation scope

The focused new selectors exercise shared-key journal collision/cold recovery,
exact signed asset guard/revocation/cancellation, payload/read-witness/bounds,
strict HTTP binary/JSON shape, and original ANY Store append/reference flows on
creation-v2 and source-v1. Exact invocation, tested-source snapshots, outputs,
failures and scoped successful results are retained in the source evidence.
No old broad lifecycle suite is used as a substitute for these changed inputs.

This source does not qualify an Apple Lib, UIKit renderer, three-application
acceptance, public activation, table editing or relation editing. Those remain
separate work and require their actual source/artifact/runtime evidence.
