# Original native replay cohort correction

Status: **SOURCE_ONLY / NOT_COMPILED / NOT_RUN**. This isolated successor starts
at `91ea7607c35983cc97919385579858cdd053b534`. Product and focused tests are
sealed at `f8deb8b338d96181fef8d6fb1f16e38780e16b80`. It does not include the separate
complete-window candidate, change any native capability, or replace a native
tree, editor, database, journal, signature check or replay worker.

## Retained failure and source diagnosis

The actual native R2 phase ended with seven top-level passes and two failing
methods. The aggregate-prefix subcase exhausted its existing four-minute
fixture context during a current read. It did not demonstrate a successful
security-limit refusal. The unchanged-intent collision subcase failed during
cold replay with the original protected projection stale error. Its changed-
intent sibling passed. Reader/export and the two ANY methods did not execute;
there is no public vector corpus from that attempt.

Retained result SHA-256:
`096ada5c9ab169aaeadd9c1623d1d594d0921caa64b3fa124a9eaa0f0691bf1b`.
Retained private phase-log SHA-256:
`ccc2f799cb725e4bcb1eadbae6b590524efb086662efd49d527c67ae17f1430a`.
The original source, runner, result and log remain unchanged. Only these public
failure descriptions and their hashes are included here, not the raw log.

The original `Storage.GetAfterAddSeq` filters by insertion `AddSeq` but returns
native `OrderId` order. The original `Storage.AddAll` assigns one insertion
sequence to every member of its batch. The former SDK per-item watermark could
therefore pass another pending member when insertion order differs from native
order, or acknowledge one sibling before the rest of its shared sequence.
These are confirmed source properties. The retained R2 log does not contain
each item's sequence/order, so attribution of its exact failing branch remains
a source-backed inference until the new deterministic native controls run.

## Completed-cohort watermark, original per-item transactions

The Object still buffers the native cursor completely before doing any writes.
It uses the actual native insertion sequence, then the actual native `OrderId`
inside each sequence. It verifies unique member identity/order and requires
every parent that is also in the pending batch to precede its child in both
the original native order and the normalized processing order. It never
generates a sequence or semantic version. Parents outside the pending cursor
retain original native admission/snapshot semantics; ordinary encrypted
snapshots can prune historical ancestors. Protected replay still performs its
separate complete signed-history and prefix checks.

An ephemeral Controller scope owns the exact member-ID slice, insertion
sequence and preceding completed watermark. Ordinary replay, activation
observation and protected projection use their existing transactions and
workers. They retain the preceding completed `AddSeq` in ordinary `_meta`
until each member has applied, been durably parked by the original schema
gate, or taken an existing typed skip path. An empty non-root record remains
an acknowledged native member even when its payload takes the original
non-CRDT skip. `Change.AddSeq`, `VersionId`, signatures, original payloads,
historical receipts and semantic winner rules do not change.

After every member succeeds, one original DB write transaction advances
`_meta`. If protected replay wrote a projection, the transaction must find the
exact last per-item semantic digest and local head position. It re-encodes
that same verified head with the final local counters and commits it together
with `_meta`; no row, effect, binding, outcome, receipt, checkpoint or native
input is dropped or replaced. The in-memory watermark changes only after the
transaction commits. Protected counter exactness and the captured ApplySeq
are rechecked. Ordinary replay keeps its original counter domain.

There is no second durable cursor, reservation namespace or completion
receipt. Aborting a scope forgets only ephemeral bookkeeping. Any already
committed per-item rows and ApplySeq remain behind the preceding completed
AddSeq and are eligible for original replay after reopening the same DB. If a
later apply fails after an earlier complete cohort, that earlier completed
watermark remains valid. If the cursor itself fails, **none of its buffered
cohorts advances the watermark**, because native-order iteration may have
omitted a same-sequence sibling anywhere in the remainder. Buffered applies
and original apply-error-over-cursor-error precedence are retained.

## A closed iterator must actually have completed

The declared native any-store v1.0.3 iterator reports a failed SQLite step
through `Err()` after `Next()` returns false. `Close()` does not return that
stored step error. Original `GetAfterAddSeq` observed neither result.

The narrow native storage correction explicitly returns `iter.Err()` after
normal iteration and always closes the iterator. A close failure is returned
only if the scan has no earlier document, callback or step error, preserving
that earlier error exactly. The original query/filter/order and callback
early-stop behavior remain. Object's own early-stopping collector records its
fatal error, so an intentional nil native early-stop cannot qualify a complete
Object cohort. `GetAfterOrder`, native AddAll, node transport and other
iteration APIs are unchanged by this source repair.

## Current reads and callback lifecycle

The original tree lock remains the one owner lock. Per-item callbacks can see
committed local work but cannot turn an incomplete cohort into an authenticated
current read: `GuardReadyLocked` refuses while replay is active. Final gap and
AfterReplay notifications observe the final success/error state with the
original `Replaying == false`. An error notification cannot recursively replay
its own incomplete scan. A successful final notification may use the existing
readiness gate normally. Existing closed/deleted/unbound admission is kept.

Internal epoch, activation and managed-source history capture uses the
explicit already-held tree and original ACL/signature readers; it does not
enter this public readiness gate. Constructor/prebind replay therefore has no
new readiness dependency. No alternate writer or read authority is created.

Cancellation before a remaining member stops the cohort. Once the successful
cursor's final member has committed, completion uses an uncancelled context,
matching original committed-work dispatch. A last AfterApply callback that
cancels the request must not turn a completed catch-up into a false gap.
The original `TestLocalWrite_CatchUpDispatchOutlivesRequestCtx` is selected.

## Bounded budget fixture correction

Only the existing aggregate causal-prefix subcase changes its construction.
It reuses the already authenticated `before.Editor` instead of doing a second
identical current read. Its 60,000-byte source carrier is deterministic owned
SHA-256-stream DATA rather than a repeated highly compressible string. This
increases the actual original raw/decrypted/decoded charge per genuinely
signed ancestor. The finite candidate ceiling is 64; the original source,
codec, history, event, prefix and semantic limits and the four-minute fixture
context are unchanged.

The fixture still requires a successful complete read immediately before
prospective preparation refuses, no journal reservation, no new native append,
and the identical authenticated current read afterward. It additionally
checks the actual retained signed history remains below the original raw-byte
and event bounds. No test runtime improvement or successful refusal is claimed
from source construction. The prior 96-candidate plan remains in the frozen
historical document and is superseded for this one subcase only.

## Scope and evidence limits

This changes the common original replay path, including ordinary encrypted
and allowlisted plaintext objects, activation controls and protected editor
history. The finite controls therefore include real signed native encrypted
causal replay/reopen, managed quote siblings/reversed insertion, partial
apply/cursor recovery, original activation and the original plaintext
allowlist. The storage and CRDT controls are explicitly DATA/transaction
controls, not signature or ACL authority.

The fixture receiver closes and reopens the same original projection DB and
native tree. It reads persisted metadata, never resets its watermark, and
seeds the original allocator from that one-object fixture DB's actual durable
ApplySeq. This is a component owner reopen, not an OS-process, network,
Swift/Apple/UIKit or production activation qualification. Original `t.TempDir`
cleanup remains; component temporary DBs are not retained after normal Go test
cleanup. All new and affected selections in SOURCE-GATES.md remain unexecuted.
