# Structural relation value v1: native implementation C

This implements the closed `pinkha-structural-relation-value-v1` scope of the approved A+C proposal. Its parent is the separate complete-table-source implementation A at `48a9dc700e6357ef9629ac4c1d7b146d0660772b`. The original Heart table topology adapter B remains required and incomplete. This source does not activate a consumer or qualify an Apple artifact or UIKit application.

## Exact writable value and native definition

The only operation is `set-relation-values` on one existing owner/property of the current managed object's original `objects` row. The owner must be an actual current native type or collection, and the object must satisfy the original owner membership policy. Only synced Array properties with the original relation descriptor are eligible. An explicit empty array is an ordinary SET of `[]`; null, implicit deletion, definition editing and another object's update are not operations in this contract.

The original ANY `validateDescriptor` and `checkDescriptorValue` functions validate the actual descriptor and every value. The new compiled binding deliberately supplies a fastjson array: a Go `[]string` would not enter the original fastjson value-check branch. Bare-any URI, string and original cardinality rules therefore remain in force. Value order and duplicates are retained. No target lookup is invented, and accepted URI syntax does not prove target liveness or grant future access.

The native locked definition facet resolves the original type/collection kind and current dependency heads. The space service reads the complete actual PropertyDef through the original Properties reader while those same ordered locks are held. It verifies that the compiled validator changes neither that definition nor the values. The original route, routed schema, native membership policy, object ValidateChange and PreValidateLocal checks also run. There is no caller-selected validator, definition registry, parallel property store or generic property-fence relaxation.

`DYNAMIC-RELATION-ITEMS-COMPATIBILITY.md` records the one explicit eligibility correction to the proposal. Original dynamic definitions do not persist Items and return actual `"Items":null`. That null is eligible only after the private native locked path proves an existing dynamic owner and the original static-owner discriminator is empty. Registered null definitions and every present non-string Items still refuse. No Items schema is synthesized, and the complete actual definition JSON remains comparison data.

## Capture and first reservation

Capture holds the original Store migration lock and the original ordered local-write dependency locks. It reads the same complete structural window, checks current writer/ACL, exact epoch/projection/native frontier and native position, and captures these additional comparisons:

- SHA-256 of the entire actual original object row.
- Exact complete PropertyDef JSON and its SHA-256.
- Original type/collection kind and locked definition-head sets.
- Presence and exact canonical anyenc bytes of the selected previous value.

These comparisons are data, not a durable authority token. An unappended preparation or commit obtains the original ordered lock set again and must match the entire captured comparison and exact reconstructed original objects payload. A changed definition, membership, object row, CAS or current writer refuses. The relation capability is momentary service availability; it does not bypass those checks.

The payload is one original non-upsert objects record with one flat owner.property SET and the original native DataVersion. The journal grammar is the relation contract; it is intentionally distinct from that objects payload version. NativeDefinitionOwners and original native object policy identify the bounded dependency set. All other canonical fields are untouched by this operation, apart from original reducer bookkeeping and normal modified metadata.

## Same journal, worker and future-history gates

The implementation uses the existing Store LockMigration, operation key, unique durable journal reservation and Group prepare/commit/status worker. The new closed journal pair is `pinkha-structural-relation-value-journal-v1` with grammar `pinkha-structural-relation-value-v1`. The existing Intent holds the canonical bounded immutable relation input. Different contracts or intentions under the same operation ID refuse; old omitted-Intent encodings remain unchanged.

The private request marker says that the original ordered lock stack already owns the root lock. Only that same call stack may avoid reacquiring the root lock inside the existing worker. It is not serialized, exposed in a request or retained as authority. Non-relation callers use the original root locking behavior.

An exact retained journal entry is loaded and verified before current definition reconstruction. If its exact native envelope is already stored, status and replay return the original CID/raw/payload through the original worker, even if the definition was later removed. They still apply the original Store owner, ACL and native-record checks. An unreserved status returns the original journal not-found error; unknown errors are not reinterpreted as absence. Explicit same-input prepare-resume does not recapture or allocate a different operation ID.

The relation candidate is an original foreign causal `objects` node with no editor Group. Before append, the existing full future structural history and Torah quote checks run and the complete fold must preserve every editor row and the full Effects list exactly. Creation-v2 and source-v1 use separate existing guard entry points. Source-v1 retains its original full source witness and stricter 2,048-node final bound. Generic post-activation property calls continue to refuse.

Existing 1 MiB native envelope/payload and full-history bounds, 8 MiB causal closure, journal row limits, 262,144-byte intent bound and 65,536-byte individual value/definition bounds remain unchanged. Individual maximum fields do not promise that their combined serialized request or final signed envelope fits.

## Transport, record and capability boundary

The four POST routes are `relation-value/capture`, `relation-value/prepare`, `relation-value/commit` and `relation-value/status` under the existing bound structural prefix. They use the original current account/run/Space/object checks, strict closed JSON decode, HTTP bounds and error/response envelope. No new read route exists: the original property/catalog read services remain authoritative.

The result contains the relation Contract and the original Record. Record.Contract is the original structural service contract, Record.Grammar is the relation contract, and NativeRecordIDs contains only the current object ID. There is no extra CompleteWindowAdmission field. CurrentWriterLeaseGranted, ProjectionQualified and GlobalConflictAcceptanceFinal stay false. Capability fields advertise only `set-relation-values` and synced scope; DefinitionEditing, TargetLivenessVerified, CrossObjectAtomic, RuntimeQualified and Activated stay false.

## Focused verification and retained attempts

The selected changed-risk tests cover shared-journal collision/isolation, creation/source commit guards including cancellation and revocation, payload/comparison ownership, the actual original descriptor wrapper, the dynamic Items boundary, and genuine creation-v2/source-v1 Store operation paths. The Store cases cover definition revision refusal before reservation, actual membership, forged comparison refusal, exact null preservation, cold prepared status/commit, unchanged editor rows/effects and opaque object fields, ordered duplicate values, explicit empty-array SET, stored replay after definition removal and the unchanged generic post-activation fence.

All actual attempts and exact tested sources are retained in the source evidence packet. The first four selected cohorts passed in R1. R2 selected only the new actual Store test and refused at first capture because of the original dynamic null-Items representation; neither subcase reached relation reservation or append. The root-approved compatibility correction and its added boundary coverage are isolated in R3. Final external terminals and source correspondence are recorded in the packet rather than inferred from this guide. No earlier rich, asset, table or broad baseline cohort is replayed.

## Source-only checkpoint; final Store qualification pending

This checkpoint is SOURCE_ONLY_UNQUALIFIED_PENDING_R4. It preserves the exact frozen R3 production source and the approved R4 test-only modifiedAt/modifiedBy bookkeeping correction. R3's original actual Store attempt failed at that test helper after the native operation path; the failure and original terminal/output remain retained. The corrected R4 Store selector has not been invoked. No source commit or policy composition changes that result or the fixed 5 GiB launch floor.

The original test worktree remains on A48a9 with its original controller and source bytes. This separate sparse checkpoint exists only to permit immutable source composition while runtime capacity is unavailable. It is not final C acceptance, native runtime qualification, Apple/UI acceptance, deployment admission or production activation.
