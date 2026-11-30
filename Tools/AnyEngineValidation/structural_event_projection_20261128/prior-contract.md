# Any native atomic split / merge: proposed reversible editor contract

Status: SOURCE DESIGN ONLY. No implementation, compiler, native action, structural test, or supported runtime capability is claimed.

This proposal closes the design boundary identified by ANCHOR-NATIVE-STRUCTURE-01. It is isolated from the published native64 source packet and does not change any accepted source or runtime receipt. W2 retains ownership of keyboard, presentation, and downstream Host integration after a supported native operation exists.

## 1. Decision and current refusal

Ordinary CRDT `OpDelete` remains permanently delete-wins. This proposal does not clear `_deletedAt`, recreate a tombstoned ID, reinterpret an ordinary delete as a reversible action, or introduce an arbitrary soft-delete field that existing readers ignore.

Exact-ID split / merge Undo requires a new, first-class, versioned **editor membership operation**: a block identity can be active or structurally retired while its complete native payload is retained. A structural restore reactivates that same identity only as the inverse of an exact authenticated structural retirement. This is a proposed native protocol and projection feature, not an existing SDK capability.

The feature remains explicitly unsupported until the new protocol's storage, replay, query projection, compatibility and qualification gates below are implemented. No thin wrapper around existing POST/PATCH/DELETE can advertise this capability.

## 2. Exact existing seams and gaps

The source witnesses are complete UTF-8 bodies, independently matched to the fixed runtime18 map and to the relevant published native64 rows. See the witness object pinned below. The review covers the named definitions, not an assertion about unexamined future branches.

| Layer | Exact existing entry points | Consequence |
| --- | --- | --- |
| HTTP / editor | `internal/server/handlers_blocks.go:blocksPatch`; `internal/editor/api.go:Patch` | Existing version + started-at guards feed a captured dataset sequence into one conditional block write. Existing create and delete are separate operations. |
| SDK request | `space/modify.go:ModifyBatch`, `RecordModify`, `ModifyResult`; `internal/spaceimpl/space.go:modifyWithWriter` | One dataset/object batch can create, update and delete in one native change. `IfUnchangedSince` and `RequireCurrentWriterFence` already exist. A committed batch can nevertheless report per-op rejections. |
| Locked writer | `internal/object/object.go:localWriteIf` | Original tree lock, catch-up, dataset CAS, native policy, preflight, encoding, current-writer append fence and original replay path are the actual integration seam. |
| Whole local preflight | `internal/crdt/controller.go:PreValidateLocal`; `LocalPreValidatorMulti` in `internal/crdt/handler.go` | A whole change can be refused before append. The editor handler currently has no such implementation. The existing getter uses `Get`, which collapses read errors into absence; a structural admission must use an error-propagating locked lookup, not inherit that ambiguity. |
| Apply / retirement | `recordModifier.Modify` in `internal/crdt/controller.go`; `newTombstone` in `internal/crdt/apply.go` | Existing writes to a tombstone are absorbed. A tombstone retains identity/version metadata but discards text, style and nav. This is not reversible membership. |
| Prepared identity | `internal/object/migration_prepared.go:preparedWriteLocked`, `reconcilePreparedLocked`; `internal/commitguard/prepared.go`; `internal/migrationintent/store.go:Reserve` | The existing signed-CID reservation, durable flush, guarded raw append and exact-CID reconciliation are useful mechanisms. Their creation/parent/reconciliation contracts deliberately require one record and do not admit a structural batch. They must remain unchanged for existing migration callers. |
| History | `space/history.go:HistoryAPI`; `Object.ColdRestore` | History exposes read-only views/diffs. ColdRestore replays the native DAG forward. Neither is an Undo or same-ID restoration API. |
| Published native64 addition | `internal/object/checked_local_write.go` | Its checked-write methods explicitly permit one existing explicit row, with no upsert. They do not supply the missing multi-record or restoration contract. |

The corresponding native64 object writer adds local predicates under the original lock; it does not change the sticky-record behavior, history API or prepared single-record restrictions. The existing record and apply semantics are unchanged in that published source map.

## 3. Native operation and identity boundary

A new dedicated SDK operation, tentatively called an editor structural transaction, owns the entire split, merge, inverse or redo. It is not a public generic arbitrary-record batch endpoint.

Its immutable preparation binds:

- Actual account, Space, object and exact native editor dataset; actual durable store identity/generation and current engine run.
- Structural protocol version and actual native writer/read authority. Caller-provided identity strings are comparisons, never authority.
- A fresh intent ID and exact operation fingerprint. Reusing the same intent with different bytes or scope is a collision.
- Exact current native heads/read-version, the dataset sequence from the same complete authorized read, and complete touched-block identities and native beforeimages.
- Exact ordered topology: source blocks, parent, adjacent siblings, touched children and the precise placement of every resulting active block.
- The supported Unicode display range and exact original inline-Markdown bytes, plus the native-validated split/merge transformation.
- The operation being inverted, when this is Undo or Redo, and the exact expected current structural receipt/version.

The native side constructs and signs one exact change. New block IDs derive from that prepared native CID, never from caller text or a retry-generated replacement. The preparation persists the exact signed bytes, fingerprint, resolved ID vector, complete before/after effect description and required inverse data before it can append.

The existing migration intent namespace is not broadened silently. A distinct structural operation kind/store contract must have its own bounded schema, durability barrier and source-reviewed dispatch. Existing migration helpers and historical receipts retain their original meaning.

## 4. Whole-batch validation and one guarded commit

Preparation and commit must use the original native object/tree ownership, current-writer storage fence and declared dataset membership checks. No external callback, network request or client computation is allowed inside the native locked validation.

Before any append, one complete validation pass must:

1. Catch up pending materialization, verify the actual target is live, and compare the exact captured heads/version/run/generation and dataset sequence.
2. Read all required current rows and topology through error-propagating native storage reads under the same lock. A storage failure is refusal, not an absent row. Reject missing/tombstoned targets, unknown schema, ambiguous order, duplicate IDs, foreign parents, cycles and unsupported kinds.
3. Validate every create, field edit, membership transition and child reparenting against the same current native state and native field validators. Validate the resulting graph as a whole. Reject the entire operation if any effect would be rejected, ignored, reinterpreted or exceed a bound.
4. Prove that only the declared touched values/membership change. Preserve unknown and unrelated block fields byte-for-byte; do not round-trip an entire record through the reduced editor.Block DTO.
5. Validate the exact native inline transformation and anchor invariants. Client-provided replacement strings alone are not proof that a split/merge preserves formatting or semantic identity.
6. Validate current writer permission again at the original durable append boundary. Read authority, current Type/dataset membership, engine run and cancellation guards stay mandatory.

Exactly one signed native change carries the complete operation. The materialized membership/record effects and their native receipt must be committed in one native store transaction before subscribers can observe the new state. Any validation failure has zero block/membership/history effects. An I/O failure after durable append is an uncertain prepared outcome, resolved by the same CID; it is not reported as an uncommitted success.

The ordinary partial-rejection apply path must not be presented as structural atomicity. The new structural interpreter must implement and test whole-group validation/application for replay as well as local append. Its causal conflict rule must be deterministic across replicas, and must never publish the surviving half of a split/merge. If that convergence rule is not implemented and qualified, the capability remains unsupported. This contract does not claim that a local tree mutex alone establishes replicated atomicity.

## 5. Reversible editor membership, Undo and Redo

Structural retirement is separate from an ordinary permanent tombstone:

- The consumed merge block remains a reserved native identity with its complete payload and creation provenance retained in the structural operation history.
- Active editor projection omits a structurally retired block only through the new recognized native membership protocol. It is not an ordinary block carrying an unknown visibility field.
- A split's newly created block can later be structurally retired by Undo, then reactivated with the same ID by Redo.
- A merge Undo restores the exact consumed block ID, payload, semantic fragments, children and sibling placement, while returning the survivor's affected values to their precise prior state.
- Each inverse is itself one new prepared/guarded native transaction. It cites the exact original structural receipt and current version; it does not delete history or reset the DAG head.
- Restore refuses a mismatched retirement receipt, different account/Space/object/dataset/store, stale current version, later unrelated edits to the affected state, permanent tombstone, incompatible schema or lost current authority.
- Redo refers to the actual successful Undo receipt and reuses only the IDs already reserved by the original structural operation.
- Complete current-state verification precedes success. A later edit may yield committed-but-modified or an inverse conflict; it never authorizes blind restoration over newer state.

No generic resurrection of ordinary CRDT records is introduced. The original permanent-delete tests and all original delete-wins behavior must remain exact.

## 6. Compatibility and fail-closed readers/writers

A new interpretation of membership cannot be written into a legacy editor dataset and rely on old clients to notice it.

The initial implementation must use an explicitly versioned native editor module/dataset contract, with a positive reader/writer capability admission. It must not silently convert an existing editor_blocks-v1 dataset. Conversion of existing documents is a separate migration decision and is outside this first structural qualification.

All supported consumers of the new contract must use its native active projection: editor block query/read, Markdown/export, subscriptions, history/inverse validation, semantic-anchor resolution and any direct SDK consumer. Retired rows may be inspected only through an explicit versioned native inspection API; an ordinary active reader cannot accidentally render them.

Legacy runtime, module, Type/dataset binding, Host adapter or client capability must refuse the new structural operation and the new dataset's normal read/write interpretation. It must not fall back to legacy editor_blocks, generic Modify, an independent POST/PATCH/DELETE sequence, or an empty-looking successful read. The new protocol needs negative tests against the actual retained legacy reader and writer paths. If an old participant can silently read or mutate the new representation, admission stays unsupported.

This is a required compatibility design/qualification gate, not a claim that today's dataVersion string or capability header already enforces it. The current Controller checks a nonempty DataVersion; merely changing that string is insufficient.

## 7. Prepared/status recovery

Preparation success means only that the exact operation bytes/IDs are durably reserved. It does not mean blocks changed.

Commit and status must verify the same full native scope and exact signed bytes/CID. Status does not append or mint replacement IDs. It distinguishes at least: prepared, committed with exact current post-state, committed but subsequently modified, obsolete precondition, and corruption/uncertain storage failure.

A lost prepare response is recovered by the same intent/fingerprint. A lost commit response is recovered by looking up the exact prepared CID and proving the full effect group. A retry cannot generate another change or block ID. A later edit/deletion is reported honestly rather than promoted to the original post-state.

Permission/run/store changes invalidate new writes. A status or recovery response never becomes authority to bypass current read/write admission. Durable append and local projection failures retain the original error and exact prepared identity.

## 8. Minimum implementation boundaries

The minimum real implementation is larger than an HTTP route:

1. A versioned native editor membership/structural operation schema, deterministic whole-group apply/replay and explicit legacy compatibility refusal.
2. A dedicated locked SDK structural validator and durable prepared-CID/status path, preserving existing generic and migration semantics.
3. Pure bounded native inline/range/topology transformation, with unsupported syntax or topology refused explicitly.
4. Versioned HTTP capability + prepare/commit/status/inverse routes using the actual bound engine/account context.
5. A Host adapter that preserves current lease/run/read/version ownership and verifies the complete returned native post-state/inverse. W2 then owns mounted keyboard and presentation use.

Candidate implementation sites are additive editor structural files beside internal/editor/api.go and internal/server/handlers_blocks.go, plus explicit new SDK object/CRDT/preparation types at the seams above. No source filenames or wire enum values in this document constitute an installed API.

## 9. Required focused controls

The new selection must independently prove the following; no old clipboard, Unicode or migration pass is counted as structural acceptance.

- Same-ID merge Undo and split Redo, preserving full payload, style, semantic identity fragments, native child topology and unaffected blocks, including cold reopen.
- Ordinary permanent delete remains irreversible; structural inverse cannot reactivate it or another operation's retired identity.
- One invalid last effect, missing/tombstoned row, malformed native field, wrong schema, storage read error or topology ambiguity prevents every effect and native append.
- Exact current writer/ACL, account/Space/object/dataset, run/generation and version refusal; authority revocation at the actual append fence.
- Lost prepare reply, lost commit reply, durable-append/projection failure and native process reopen recover only the original signed CID and ID vector, without duplicate blocks.
- Before/within/after semantic anchor splits, partial-range split, adjacent merge, nested formatting, ordinary links, RTL, emoji, combining characters and invalid UTF-16/grapheme boundaries. Unsupported forms must be explicit refusals.
- Subscribers and current reads observe a whole structural state; deterministic replay and multi-peer concurrent structural/ordinary changes never expose a partially accepted group.
- Legacy/new readers and writers fail closed across the version boundary; old generic mutation cannot bypass membership rules.
- Current Host lease/presentation lifetime, stale Undo/Redo and changed readback produce refusal or uncertainty, never optimistic saved state.

Source-level constructor and pure transform controls precede finite native qualification. Runtime and resource release remain Root-owned. This document selects no runtime and changes no existing acceptance floor.

## Source pins

- Complete source witness Git blob: 2a72aacd15c1c2d47320d539404854aee1c930ec; 409477 bytes; SHA256 863e844f82cd2d5f02396b8f9d69acb6aafe0f64e8ae4f34c5c3029ace2a40c0.
- Runtime18 base map: 1bb7c086f3d28a8e7c2aedee26656a2ba40b71b3; 369957 bytes; SHA256 3552d6f65350c1eba2e9763c7f9a9daa64ada0335f64020ad585fff4a0e286e4.
- Published native64 production map: 4387f42b1e4787bc7683c8cfc6e4892dac87ec30; 372320 bytes; SHA256 437ded56616ae2c342076aaad30e8bf56c0a6d5e2033a9146de1676985027c66.
- W2 finding: 36a630e0b44986621275fb909b0c9c69f6d05710; 6011 bytes; SHA256 34caee56db65ba2715d190ae83a6fb84341fe2bdfd3d927157684616c2d6601c.
- Current73a Host AnyEditorDocumentStore: 11711 bytes; SHA256 1ea82b556e9f16b7903de03bbe435a249c6c922ade9798a01d648c8394c2604d.
- AnyNativeBlockCreator: Git353e8ed40134888e20884f0627b48c0d628fc14f; 12014 bytes; SHA256 6bea1d2f1108cf737d68f91cf891c901e0140212b574aaf9e42fa63b392fd652.
- Existing semantic-anchor capture/resolution: Git27aa16545df410e3fb3ce88f826f6ea4288af056; 5873 bytes; SHA256 a40680e4a53afe3d784e1846c835027ff22fb1885159492316e54b5505d7f401.
- Existing inline-Markdown parser: Gitc3f41e3e7c445a55176fdf7beaf5de6fb0356f8b; 41061 bytes; SHA256 c537820797785b9f4f3bd00533706c16145c91e5f6999936a9b97243c4d9a483.

The exact d925 source-only clipboard packet explicitly records AnyStructuralSplitMergeImplemented=false. That history is retained unchanged. This proposal does not close that flag.
