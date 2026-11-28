# Structural editor event-set projection: replay algorithm and unresolved activation boundary

Status: PURE PROTOTYPE AND SOURCE FEASIBILITY ONLY. Native structural capability remains UNSUPPORTED. This is a proposed protocol supplement to 1d5d0eb037d1d116823aef93beb69e7d6d889e30, not an implementation or runtime qualification. The published native64 maps, ordinary CRDT semantics, existing migration prepared operations and W2 UI remain unchanged.

## Decision

Use a distinct, immutable operation-event dataset and a derived active-editor projection if, and only if, an enforceable compatibility boundary is supplied and qualified. Do not write reversible-retirement fields into the ordinary editor dataset. An event describes one bounded structural group; the group is either wholly projected or explicitly conflicted. Local append acceptance is not final global conflict acceptance.

The replay choice is deterministic causal ordering with a native-CID tie-break. The legacy-denial choice is still blocked: the examined engine cannot infer that an unknown dataset/module is unsupported rather than empty, and current account-key ACL checks do not distinguish two binaries holding that key. No source implementation that advertises this capability is authorized by this packet.

## 1. Exact current seams

| Current source seam | Required use or limitation |
| --- | --- |
| object.localWriteIf and the original tree/current-writer fence | Preserve catch-up, error-propagating current reads, actual scope, writer and ACL checks. Local beforeimage comparison alone does not establish replica convergence. |
| object.replayLocked / replayItem | The current cursor is local AddSeq. It may drive ingestion, but must not be the replicated semantic conflict order. A new projector must retain native causal parent information that the current replayItem projection does not itself carry. |
| Controller.ApplyChangeWithResult | Current per-record/per-op rejection may retain valid siblings. A structural group must not be represented as an ordinary batch and then described as atomic. |
| Controller ApplyHook and existing native WriteTx | A possible integration seam for one event plus its complete projected row/status/receipt/watermark delta; the exact transaction wiring remains to be implemented and qualified. |
| guardedTreeBuilder and NativeReadSnapshot | Keep cryptographic/historical ACL verification and current native read ownership. Unknown handlers are not a legacy feature floor. |
| PrepareChange, CheckPreparedPayload, ResolveRecordIds and the existing prepared journal pattern | Preserve signed-byte identity, durable reservation and exact-CID reconciliation as mechanisms. Existing single-record migration contracts stay unchanged; a new structural journal/operation contract is required. |

These seams are in the complete original witness 2a72aacd15c1c2d47320d539404854aee1c930ec, plus the finite read-gate closure 7a801a56422767017584ad4747851b494d956949. They are source observations, not new native execution.

## 2. Event identity and admission

One signed native change carries one immutable structural-event envelope, not independent raw per-block operations. Its schema is bounded and closed: operation kind, exact account/Space/object/dataset/store/run scope, protocol identity, native parent set, intended affected identities and topology, complete semantic beforeimages, explicit effects, prepared intent fingerprint and any inverse receipt dependencies. A duplicate native CID with different event bytes is corruption, never an overwrite.

The event-set importer must retain the native signed PreviousIds and all causal ancestry needed to establish order. A parent change from another dataset contributes a causal node even when it has no structural effect. Missing ancestry is pending input; an unavailable or incompatible snapshot is refusal. Local AddSeq, applySeq, arrival time, process order and receipt retrieval time never decide replicated acceptance.

Native event and field versions must use the existing native representation and comparator. The model's printable IDs and version strings are only deterministic stand-ins. Its synthetic created ID of eventID:slot is not the native record-ID formula.

The existing native ResolveRecordIds resolves empty upsert IDs after PrepareChange has produced the signed CID; its first auto-ID is DeriveRecordId(ChangeId), with numbered suffixes for subsequent empty IDs. A real new envelope therefore needs symbolic creation slots in the signed payload and a deterministic resolution rule after signing. It must not embed its own not-yet-computed CID in its payload. The exact resolved vector, raw bytes, payload fingerprint and scope must be durably reserved before append. The current migration implementation's len(ids)==1 and one-record restrictions are not relaxed by this proposal.

Before append, the actual native owner validates all effects on a private draft under the original tree/current-writer fence. Every lookup propagates storage errors. All target and topology constraints, field validators, supported inline/range transforms, permanent tombstones, identity collisions, namespace membership and inverse dependencies must pass before the event can be signed/reserved/appended. Unsupported block kinds, malformed Unicode boundaries, ambiguous order or omitted causal birth dependencies refuse. Caller strings do not create authority.

## 3. Deterministic whole-group replay

Given a complete admitted event set, start from an exact, admitted baseline. Maintain a ready set whose native parents are already accounted for. Repeatedly take the smallest native CID in the ready set using one specified byte comparator, apply that event, then release its children. This is a deterministic topological order. All replicas with the same admitted baseline and complete event set must derive the same order and result, independent of delivery.

Ordinary edits within the new protocol retain native version-based field resolution on active identities. They are still immutable events; they do not bypass the projector to mutate the resulting rows. Existing ordinary CRDT datasets remain on their original implementation. New protocol operations on a structurally retired or permanently tombstoned identity refuse; references to an identity born from another event must have an admitted causal birth dependency.

For a structural event, compare the full declared semantic beforeimage and every prerequisite against the current canonical projection. Validate every effect and every resulting topology edge in a private draft. Only after the entire group succeeds may all dirty rows and the group receipt enter the projection. Any mismatch makes the entire group a typed conflict with zero projected effects. Do not retain the valid first half when the last effect is invalid.

A later-arriving concurrent event may sort before an already projected group. Recompute the affected canonical suffix: the previously visible structural group may now conflict, its tentative retirement/create/update disappears as a whole, and dependent events are reconsidered. A dependent edit to an identity created by a rejected split is explicitly rejected rather than attached to a different record. A local committed response must therefore report its qualified frontier and provisional projection status; it must not promise global irrevocability.

Disjoint record operations commute in the model. Forward structural beforeimages conservatively include each touched row, so a concurrent change to an otherwise unrelated field on that same row can reject the forward operation. The prototype does not claim fine-grained commutation for every field or native CRDT operation. Whole-group conflicts are deliberate and visible.

## 4. Identity, retirement, Undo and Redo

Reversible structural retirement belongs only to the proposed new module. It retains the full payload and original birth identity in that module's event/projection contract. Ordinary permanent deletion remains irreversible and delete-wins; a structural inverse cannot clear an ordinary tombstone, recreate that ID, or restore its discarded body.

An inverse refers to an accepted exact receipt, the original native ID vector, its recorded inverse effect vector and the current relevant field/membership versions. It must retain actual current authority and the same scope. Restore requires the exact retirement being inverted and the same birth identity. A changed affected field, changed membership, wrong receipt/vector, foreign scope or permanent tombstone refuses the whole inverse.

Unrelated newer fields on a surviving row are not restored from an old whole-row snapshot. The inverse rewrites only its recorded affected values and preserves unknown/unrelated fields and their versions. If Undo retires a row originally created by split, the complete created row is checked before retirement. Redo is the inverse of the actual successful Undo and restores the original identity; it does not allocate a retry replacement.

The model's generic effect language is intentionally smaller and less authoritative than a production split/merge grammar. It assumes admitted immutable scope/signature/causal inputs; it is not a complete native envelope validator. It models deletion of existing identities, representative set/create/update/retire/restore effects, and exact receipt checks. It does not qualify arbitrary delete-of-absent behavior, all AnyEnc operations, text/anchor transformations, child-topology validation, authentication, ABI or persistence.

## 5. Atomic projection, uncertain outcomes and crash recovery

Immutable native append and semantic projection are separate facts. A signed CID can be durably appended while its projection is pending or conflicted. The new native status contract must distinguish prepared, appended-awaiting-projection, locally projected at an exact frontier, conflicted/obsolete, subsequently modified, and corrupt/uncertain storage. None is silently promoted to exact current post-state.

Compute a bounded dirty-row delta in private state. Publish all its row changes, event acceptance/conflict receipts, projection frontier and watermark in one storage transaction, then notify subscribers. If a complete projection cannot be established, readers must receive a pending/conflict/refusal result rather than stale data labeled current. A physical ingestion cursor is not that semantic frontier.

Use the original current-writer and signed prepared append fence for commit. Before append, fsync the exact prepared bytes/IDs/fingerprint under the new dedicated journal contract. After an uncertain reply or restart, status reconciles the exact signed CID and durable projection state; it never appends, re-signs or allocates another ID. A failure after native append retains the original identity and error. Native fault controls must cover reserve-before-append, append-before-projection, transaction failure, projection-before-reply, cancellation, cold reopen and later concurrent conflict.

The pure model's cold reconstruction compares event-set reductions only. It is not a crash-injection, fsync, subscriber atomicity or native-process recovery result.

## 6. Bounded work and checkpoints

The pure reference reducer is limited to 256 supplied events. Its incremental path appends directly when the event's parent set exactly equals the current qualified frontier and no causal input or prior budget failure is pending. The 1,000-event control records no full reference rebuild and one dirty row per successful ordinary local-head edit. On a later concurrent event requiring an over-budget rebuild, it explicitly marks the projection unqualified.

That control is not a production complexity guarantee: the model retains its entire event map, some prerequisite checks traverse ancestry, and debug output clones the state. It does not implement a disk index, stable checkpoint certificates, history garbage collection or bounded total history storage.

A production projector needs a bounded causal/order index and checkpoints that bind the complete canonical prefix, ancestry, exact schema, rows, native versions, birth/retirement identities and receipts. A late insertion before a checkpoint invalidates that checkpoint; it cannot be silently folded onto an incompatible old projection. Keep immutable history available unless a separately qualified causal-stability/epoch protocol permits pruning. A checkpoint is an optimization, not authority to forget concurrent history.

Ordinary local-head updates should use the indexed frontier and write only dirty rows. Concurrent recomputation can proceed in a bounded private suffix/shadow state; if the declared time, memory, event or ancestry bound is exceeded, retain the events and report pending/refusal without publishing a partial current projection. The actual checkpoint/invalidation algorithm and its bounded native storage implementation are open qualification requirements. No O(history) whole-document rewrite per keystroke is proposed.

## 7. Legacy denial: precise unresolved blocker

The finite source continuation read and whole-hash matched eleven public files totaling 235,582 bytes. All eleven rows are byte/mode identical in original 3552 and published 437d. Complete bodies and verbatim metadata observations are retained in the closure packet. The large Store response initially truncated in transport; its two bounded whole-hash re-reads reconstructed the exact complete source without weakening the metadata gate. That failed transport remains preserved.

localguard.go:323–334 implements RequiresNativeDatasetRead only by inspecting already installed canonical GuardedHandler registrations. Unknown dataset names return false. Its history gate recognizes only installed guard root seeds. guardedTreeBuilder:188–190 returns nil for an unknown decoded inner dataset after preserving crypto/ACL validation. These are actual source paths; no hypothetical new handler is assumed installed in an old binary.

query.go:773–816 explicitly permits unknown unmaterialized datasets to resolve as nil/nil. Count returns zero, Iter is empty, One returns ordinary not-found and Snapshot may be empty. Native-required registered datasets use a separate typed error. Module-definition ErrUnknownModule and invalid/unregistered catalog state do not convert those generic reads into blanket unsupported-protocol refusal.

NativeReadSnapshot checks current account-key ACL permissions under its original lock/transaction ordering; it does not attest an executable version. The review has not identified a way for that existing gate to distinguish two binaries possessing the same already-authorized account key.

Therefore an advisory protocol version, a new module/dataset name, an HTTP-only gate or unchanged account ACL is insufficient. Enabling this feature requires either a proved existing lower format/open/authorization boundary that rejects every unsupported admitted engine, or a separately enforceable participant/key/runtime admission regime that excludes such engines before any protected-state access. No such regime is delivered here. It must cover actual generic query/aggregate/subscribe/history/export, Modify/Delete, inbound replay and cold open, not just a new UI route. No key rotation, ACL mutation, participant exclusion or store migration is authorized or performed.

Until that boundary is specified and qualified, the concrete recommended behavior is explicit unsupported structural operations. Keep ANCHOR-NATIVE-STRUCTURE-01 and AnyStructuralSplitMergeImplemented=false open. Clipboard, Unicode, C20, migration and native64 evidence do not close them.

## 8. Exact pure observations and preserved failures

- Current model: Git 55a7310cbf42eaa93d8775c1367177ff98fee506, 13,102 bytes, SHA256 ba1f4893afa84b05293a596bc4c3d687792b80b245dfeb1ac156ec3f7a806f99.
- Current controls: Git cff998a93a51d0006dbaa34c0729e526b7f61f6c, 13,633 bytes, SHA256 be8f4eb1efd5c1abfe3ddd2f6a4514811dd4aa89161a4d4a64c21568039a167f.
- Actual pure V8 result: Git 72c59cc2b52e2345cff545c1b0917cabe8dcd233, 3,340 bytes, SHA256 adff639fd120038d95fc9838588490215459e362471ded0263b038ba125e0e23. Twenty cases, 429 assertions, 82 delivery orders; intermediate prefixes compare to the bounded reference.
- Preserved initial controls: Git ca39acc5d963c0fd9c6e27e1bae56d85569085b7, 13,501 bytes, SHA256 de1907606d992fed736339ea316150c9e5c582e927a9a469b07c17172f409bf4.
- Actual initial failure: Git f74522f03e8c19710ea16491e8e8ad5e9d15b762, 879 bytes, SHA256 b70d772b8cc671791c5fb116f62095fd8b988f7ba36e753e945cd2f26f0a8ad2. The 1,000-edit fixture used lexically older version strings and therefore exercised LWW no-ops; the test successor uses newer versions and asserts the actual final value. The model body was unchanged by that correction.
- Legacy source closure: Git 7a801a56422767017584ad4747851b494d956949, 14,363 bytes, SHA256 64d0424d5ff920e0b7663d089bb11c50dcf2ae42c126de66986a3c4846dd8eb7.

All pure execution was within V8 functions. No compiler, Go/Swift test executable, native/account process, project source installation, engine map mutation or runtime gate release occurred. The controls test a proposed abstract reducer; the native algorithm, compatibility boundary, transform and persistence work remain unimplemented.
