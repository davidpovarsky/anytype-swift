# Protected structural control replay — isolated SDK787 source

This checkpoint adds a private replay route for a verified signed structural activation record. It records a historical observation and the native replay position atomically. It does **not** enable a structural editor projection or advertise a new native capability.

The source map contains 787 SDK files (7,223,830 bytes), derived from the exact previously qualified SDK767 map by 20 additions and two replacements. The bundle supplies 41 whole source bodies; 746 unchanged original SDK bodies remain required. All existing source modes are preserved. Reversing the 22 declared map actions restores the whole SDK767 map exactly.

## Implemented source boundary

The native Object callback intercepts the closed signed control DataType before ordinary dataset dispatch. It verifies the actual encrypted record, historical author and ACL-at-change, complete signed ancestor prefix, and current native heads. A cold reader may replay before Object.New binds its tree: the callback has a private synchronous construction fence and validates the actual tree/Controller identity. No local writer key or origin private journal is needed for historical replay.

The CRDT layer writes an immutable private observation and its own native AddSeq in the same owned outer database transaction as replay metadata. Failed writes roll back, metadata mirrors change only after commit, ambient transactions refuse, and repeated observations cannot capture later unrelated progress. Ordinary CRDT/tombstone APIs remain unchanged. The control produces no editor apply event and retains ProjectionQualified=false.

The tree-derived key correction follows the original commitguard.CheckPreparedPayload implementation. The preserved direct-ACL-key predecessor is not the intended current dependency.

## Exact source and controls

- source/sdk contains every supplied SDK afterimage. SOURCE_BUNDLE.json closes all source/map/tool pins and source provenance.
- PROTECTED_REPLAY_PROOF.json contains complete literal source inverses and the actual historical-author, constructor and transaction boundaries.
- selection/REPLAY9.json names the six native Object controls and three DB controls, plus four DB children. All are mandatory in a future admitted run; none has run.
- selection/UNRUN_SDK_CATALOG.json keeps six distinct unrun cohorts individually identifiable: 48 parents and 69 children across four SDK test packages. These 117 prospective structural events are unrelated to the Native97+retained20 acceptance count.
- The already qualified reducer15 remains compile-only helper source. Its accepted runtime evidence is reused; the catalog does not rerun it.
- The actual ANY editor clone and its separate one-parent/three-child controls are outside this SDK map.

The signed native fixture uses real disposable keys, signed ACLs, native encrypted records and storage with an explicitly synthetic stateless editor clone. It is not a full Store, server, HTTP, application or remote-account acceptance test.

## Preserved corrections and reviews

The carrier retains the original constructor string-version error, direct-read-key history, and DB collision test that also changed the sequence number. Current fixtures use an integer HandlerReg.Version while retaining wire DataVersion, require the existing per-tree KDF, and test changed bodies at the original sequence number separately from a changed-position conflict.

The Root KDF peer, C signed-fixture peer and N DB transaction peer are retained verbatim with their limited source-only scopes. N's DB peer covers the corrected exact fixture. The actual protected Object hook, remote/cold integration and projection boundary still require Root's independent review. Earlier proof fields recording that peer as pending are preserved as the state at their freeze.

## Runtime and compatibility boundary

No source in this carrier was parsed, compiled or executed as this SDK787 graph. The SDK767 metadata result belongs to its unchanged historical source only. Fresh dependency discovery is required for the four test packages and three optional service/API packages declared in the bundle; six source import edges were outside the old metadata result.

No existing native map/profile, runtime source, branch owned by final integration, or application route is changed by this carrier. Native117, Swift23, N64, C16 and Apple gates are unchanged. No failed or retired cache is admitted here.

A successful historical control observation is not a current structural projection. Actual compound structural operations, epoch admission, old-writer conflict handling, semantic-lineage projection and full Store/service compatibility remain unsupported until their concrete source and runtime evidence are qualified.
