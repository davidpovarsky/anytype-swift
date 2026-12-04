# Original Heart-owned table observation

SOURCE ONLY. All seven new test methods are NOT_RUN. No compiler, native runtime,
Apple artifact, profile selection, writer activation or UI call is qualified.

Base commit: 73316c1257037cc709cc811225fd037d066e583a.
Base tree: b93f7420c98853946cd3c75353ea3efc07aa4071.

## Implemented source

The original clientlibrary entry is PinkhaObserveLoadedTable(token, requestJSON).
It uses the existing middleware instance and the existing
pinkha_loaded_account_witness build condition. The exact closed contract is
pinkha-heart-owned-table-observation-v1, retained in observation-v1.json.

The application retains its real lifecycle/session locks and calls the original
loadedWitnessAccountLocked and validateLoadedWitnessSessionLocked validators.
The actual wallet, derived account, owned directory lease, full non-app-associated
session and current application component are checked again after capture.
Caller account/Space/object/table IDs are comparisons, never ownership tokens.

The original private Space controller supplies its current loader process.
That loader's actual private completed component supplies the retained client
Space. These sibling seams are necessary because ordinary Get/getCtrl/WaitLoad
may start or wait for loading. None is called. The personal process delegates
only to its already-existing concrete loader. Unsupported/tech/virtual owners
remain unavailable.

The real client Space retains its original retirement/publication gate, acquires
the existing native ACL read lease and requires the actual account public key
and current reader/writer/admin/owner permission. The private object cache uses
Peek(false), then the original object's TryLock. It checks current cache pointer,
closing/deleted state, exact original Space/object/tree/root/ACL identities and
native heads before returning. No loader, arbitrary authority callback, event,
NewState, NewTable, normalization, Apply or second engine is invoked.

Every layer rechecks its actual retained pointer/context. The result describes
that local capture, not a future lease or remote freshness guarantee.

## Snapshot and limits

Capture uses only RootId and Pick to traverse the actual root's reachable graph.
Missing blocks, ID mismatch, cycles, repeated ownership, impossible cell
membership and finite bounds refuse the whole read. Original known model fields,
child order, native IDs and unrelated reachable blocks are retained using the
existing generated protobuf serializer. Returned bytes and slices are detached.

The typed view recognizes original TableColumns/TableRows, native columns/rows
and sparse native text cells. It never fills missing cells. A valid bounded graph
with an unsupported shape retains all native records and returns supported=false
and topology=null. Supported means recognized topology, not editing permission,
default fields, normalization or lossless support for arbitrary future wire tags.

The response includes the actual root bytes/ID, current heads, original document
ChangeId and actual ACL identity/head/permission. All mutation, runtime,
activation, remote freshness, state persistence and unknown-wire preservation
claims remain false. Current generated model.Block drops unknown future protobuf
tags; original signed history is untouched, and no stronger preservation is
claimed. A nil old command result is not a native ACK.

Fixed bounds: request/token 16 KiB; identifiers 4,096 bytes; reachable graph
4,096 nodes/depth 64; each block/root 256 KiB; total model bytes 4 MiB;
128 heads; final encoded response 8 MiB. These are observation limits.

## New test source — NOT_RUN

1. TestManagedTableObservationClosedWire: duplicate/unknown/missing/trailing/null
   input and read-only serialization.
2. TestManagedTableSnapshotPureSparseCapture: Pick-only capture, sparse cells,
   detached known fields and unrelated native block preservation.
3. TestManagedTableSnapshotRejectsInvalidGraph: cycles, missing blocks,
   repeated ownership, wrong IDs/membership, depth and cancellation.
4. TestManagedTableSnapshotPreservesUnsupportedKnownFields: native unsupported
   layout retained without the original normalizing table helper.
5. TestManagedTableLoadedCacheAdmission: original private cache/Peek path,
   zero loads, busy/closing/deleted/replaced/wrong owner and detached revision.
6. TestManagedTableLoadedSpaceRefusalsDoNotStartLoader: unstarted, busy, closed
   and forwarding loader refusal without initialization.
7. TestManagedTableObservationOriginalAccountSessionRefusals: existing real
   account/full-session fixture; wrong, revoked, busy, canceled and missing owners.

The application test uses the existing additional
pinkha_loaded_account_witness_acceptance build condition. The minimal cache/unit
fixtures are explicitly not real account/signature/ACL/runtime qualification.
Successful end-to-end original-owner observation remains an actual acceptance
requirement. No old test cohort is replayed or inherited.

## Unimplemented writer boundary

The separate writer-intent proposal describes the next native row-header
operation and an optional intention in the same original signed pb.Change.
No protobuf tag, generated code, mutation path, profile or writer flag is changed
here. IntegrationName retains its genuine existing API attribution.

Actual native CID/raw readback, whole effect preservation and original history
lookup are required before a committed receipt. Missing/pruned history or
uncertain pre-persistence state never authorizes automatic retry. Full Heart B,
including writes, durable recovery, runtime and original editor integration,
remains incomplete.
