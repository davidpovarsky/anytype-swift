# Structural managed assets: proposed next native slice

**State: frozen design only.** The base is native `7fa218901fd30d56931903bb315c35dce34517b5`. No implementation, tests, publication, Apple artifact or runtime admission is included. The sealed 7fa/a26 Apple build continues independently.

## Two durable operations

The first operation appends one immutable **original `managed-asset-v2` record** to `managed_document_assets` in the actual managed root. It uses the original metadata/content validator and native asset-ID calculation. The new explicit structural contract is required because the old generic managed writer deliberately refuses fresh changes after structural activation.

The second operation inserts, moves or removes an explicit **`managed_asset` reference block** through the same original structural Group worker. It has a different operation ID, journal contract, native CID and outcome. It does not change asset bytes. If the asset succeeds and its reference fails, the asset remains retained. There is no cross-dataset atomicity or implicit garbage collection.

The reference field carries a typed native asset witness and presentation (`file`, `image` or `pdf`). It never passes an asset hash as a Heart `targetObjectId`, a FilesV2 root, or a Markdown image URL. A separate typed read wrapper derives reference rows from the same actual original complete snapshot; the older complete and rich-style read DTOs stay unchanged.

## Reuse the exact durable envelope

The smallest recovery design is the existing prepared raw/payload/intent row in the original migration journal. Add two closed formats at its **existing operation key**, rather than a metadata-only queue or a second upload store. The original first-envelope reservation, transaction, durability barrier, native storage lookup and current ACL checks remain authoritative.

The unchanged outer asset content limit is **4 MiB**. Complete structural history also imposes **1 MiB per raw/decoded envelope**, **8 MiB full logical history**, 4,352 native history nodes and 32 parents. A valid 4 MiB upload is therefore not necessarily structurally appendable. Prepare must validate the actual signed candidate and its future causal window, then the full canonical journal row including base64 expansion. An over-bound candidate is refused before reservation or append.

No large-asset exemption, history truncation or global cap increase is proposed. The existing FilesV2 full payload path (up to 512 MiB) and Heart file uploader are possible later integrations with their own identities and explicit contracts. They are not interchangeable with this managed asset tier.

## Exact original seams

All SDK paths below are relative to `any/.runtime-artifacts/sdk-source/`.

| Existing source | Reused responsibility |
|---|---|
| `space/managed_assets.go` | Original upload metadata/content checks, 4 MiB limit and six-key `ManagedAssetReference`. |
| `internal/object/managed_assets.go` | `managedAssetID`, `managedAssetRecord`, `parseManagedAsset`, immutable `managedAssetHandler.BeforeCreate`, original readback. |
| `internal/object/managed_source_assets.go` | Original source-v1 bootstrap and exact native asset-row proof. |
| `internal/migrationintent/structural_editor_group.go` | Physical Store binding, shared operation key, first raw/payload reservation and durability. |
| `internal/object/structural_editor_group_prepared.go` | Stored-record-first replay, current CAS before unappended work, original commit/status worker and single exact CID. |
| `internal/object/structural_managed_capacity.go` | `structuralPreparedHistoryFits` with actual candidate bytes, parent closure and original logical charging. |
| `internal/object/structural_payload_bound.go` | Original compressed-frame/decoded-size admission before Codec allocation. |
| `internal/structural/torah_quote_fold.go` | `ProjectTorahQuoteWindow` over one additional authenticated foreign causal node as future DATA only. |
| `internal/object/structural_editor_rich.go` | Captured field guards, native position allocation, protected subtree checks and original Group mapping patterns. |
| `internal/spaceobjects/structural_editor_complete.go` | Existing Store/`LockMigration`/owner/journal/worker orchestration. |
| `internal/commitguard/guard.go` and original managed/source guards | Final one-use native storage transaction and current ACL; no caller-provided bypass. |
| `any/internal/server/handlers_pinkha_structural.go` | Existing captured run/Space, strict closed JSON decoder and outer result/ACK semantics. |

The asset candidate has `Editor=nil` in the original causal representation. It must not be passed as a fabricated editor Group to `BuildPreparedCompleteEditorProjectionBatch`, whose existing contract correctly requires a real editor candidate. The original pure complete/quote fold can verify the future foreign-node closure without publishing it or inventing local native ordering.

## Reference read: native proof from the same capture

`Supported=true` requires more than a recognized `managedAsset` field. Native must verify the referenced CID, exact retained raw/payload hashes, original `managed-asset-v2` parser and content digest, actual account/Space/root, and all six asset metadata values against the **same captured native history** that produced `Window`.

The original `Object.ReadTorahQuoteInsertions` already holds `tree.Lock` while it verifies the epoch, retains `epoch.prefix.history.Records`, constructs the complete Window and performs final position/frontier/reader-ACL checks. The proposed narrow refactor extracts that existing locked pipeline into a private typed read-context helper. The old public read remains behaviorally unchanged. The new sibling reader calls the helper once, joins references against its already-owned Raw/Decrypted records with the original Codec/asset parser, then performs the original final fences before releasing the lock. It does not call the public read twice, issue a second `ReadManagedAsset`, use a later row or accept caller-supplied authority.

Unknown, forged, absent or mismatched reference witnesses remain preserved in the original canonical Window and produce `Supported=false, Reference=null`. Corrupt actual roots/history/assets, missing required ancestry, changed reader authority or failed original fences fail the whole read. Newer frontier nodes alone do not make a historical asset witness stale: its exact record may remain valid in the current closure without being a current head. A later content retrieval still uses the original current-ACL/hash-checked reader; this observation grants no lease or future availability.

The original source-v1 final witness also has a stricter **2,048-node** ceiling in `commitguard/managed_source_structural.go`. Its prospective check remains unchanged. The general 4,352 history-node ceiling and small asset bytes do not establish that a source-v1 candidate fits.

The intended paths also explicitly include `internal/migrationintent/torah_quote.go`, whose existing `structuralGroupJournalFormat.valid()` must admit the two new closed format pairs. All four old pairs and the shared operation key remain unchanged.

## Proposed wire and sequencing

`proposal.json` is the exact versioned DTO/route/behavior proposal. `native-paths.json` is the intended closed implementation scope, including why each original seam would change. Both are proposals for root review, not proof that those APIs exist.

1. Capture a genuine current complete window and upload metadata under the new append contract. The result does not claim that a signed candidate has been admitted.
2. Prepare with strict base64 JSON input in `X-Pinkha-Structural-Asset-Input` and the original bounded raw binary body. Native validates bytes, creates the first signed record, checks actual capacity and durably reserves it. No native append occurs during prepare.
3. Commit/status use the exact captured metadata input and the stored payload, without resending bytes or regenerating the CID. Exact durable history is reconciled before current-state reconstruction. A changed current frontier makes an unappended reservation obsolete; an ambiguous outcome requires same-operation status.
4. Read the stored asset and a fresh complete window. An asset append changes the frontier; a pre-append CAS must not be relabeled as current.
5. Capture and commit the separate reference Group. Native rechecks the actual signed asset witness, same account/Space/object, current writer, immutable intent, protected lineage, native placement and complete Group outcome.
6. Independently read current reference state. An append receipt never means the reference is applied, and a record ACK never means global conflict acceptance is final.

Exact replay and cold status retain the original physical Store generation and current writer checks. Read-only historical replay remains separate. Original generic managed/legacy fences and old complete/rich operation sets do not gain new permissions.

## Changed-risk validation after approval

Only new/affected selectors are proposed: closed journal collisions and full serialized row bounds; actual native asset prepare/commit/lost-ACK/revoke/cold recovery; same-root reference insert/move/remove with protected/unknown field preservation; original creation-v2 and source-v1 Store joins; and the new transport/typed-read shape. No tests have run. No replay of the already passed rich lifecycle is requested without a concrete changed-input need.

Root owns public Swift DTOs and coordination. Original renderer work remains with native_editor. This design does not alter Notebook or Otzaria consumer files, current capabilities, or the in-progress sealed Apple build.
