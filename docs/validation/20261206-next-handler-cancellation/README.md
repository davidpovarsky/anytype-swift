# Actual original baseline — 6 PASS / 1 FAIL

The corrected unchanged-product baseline10dde84ad4bfdbc19b92c2cd14c4a0cb2d38480a ran all seven methods under native Thread Sanitizer and ended07:48:01UTC, exit65. Six passed. During real captured-state destruction via original CancellableHandler.cancel and Combine.AnyCancellable.cancel, reentry observed snapshotCount1 instead of0. The original native stack, exact executed binary and full xcresult/log are retained.

The sanitizer compile flag and loaded runtime are observed. **No Thread Sanitizer data-race diagnostic was emitted.** Three separate Thread Performance Checker QoS warnings remain visible. This is an actual observable-state failure during destruction, not an invented sanitizer report.

The candidate d96af73e7a47502f14721b90587f5a87bd064f69 retains the exact same corrected seven-method fixture SHA f5e209d9636cabb13f6326a0fb2ce4d3a9b219b7d04061e743b47c8738158bf9, including all29 assertion calls. Only the private original cell differs. Candidate execution is still pending; source review alone is not acceptance.

Packet: /Users/m1/builds/pinkha-next-255b921a/handler-cancellation-evidence/original-handler-cancellation-baseline7-r2-native-red.tar.gz

137229902 bytes; SHA256 cf4cb05688c8777107fa0d799f354bf005f5424f9c770f743112722c7ce6a863; 2387 members all verified; manifest.json. All70 original inputs and658 dependency source files/three pins remained stable. Native/resolver PID/groups were closed before sealing or reuse. The R1 zero-test fixture compiler failure remains separately retained; see FIXTURE_ASYNC_GATE.md.

## Original scope and provenance

# Original HandlerStorage cancellation cell

Owner: conv-255b921ab603498188a57fe1ea49dfdb / agent-3f0aa566e5f5467cb3a39b8f30884658. Asana:1221198397045000.

## Frozen baseline

Base73da59e0df4a5291d381e1413e6d1336a71cab2a is the current qualified union. The original private cell remains byte-identical to anyproto/anytype-swift develop7f4faf14b1d14274564a182c223d408527ce028f, blobacb2a5aed1317029d3d734a79a468715575be52c; SHA256 949c1064aa9719e5f6461c759cb5d21b0bb9ab51dcdbf2cc3c03db2b1cbd9550. Original Notifications/Process subscription services call this actor and return its native Combine tokens; those consumers remain untouched.

The actor reads/prunes a private optional handler while the returned native cancellation token can set it to nil from another executor. This is a concrete source-level synchronization gap. A native race has **not yet been reproduced**.

Seven new methods exercise only the original public actor and actual AnyCancellable. They preserve future-snapshot cancellation, token deinitialization, already acquired snapshots, registration order, concurrent independent cancellation/read/add, and bounded captured-state destruction that re-enters the original actor. No copied cell, replacement publisher, synthetic SDK or service is included. The immutable token transport in the fixture does not serialize the product's cell access; each cancelling worker owns a distinct token.

All seven methods are currently **NOT_RUN**. Planned qualification uses the entire genuine original AnytypeCore package and original dependency graph on an admitted Mac. Thread Sanitizer support/dispatch and the exact native command will be recorded from the actual installed toolchain. No App or service integration credit is claimed. The baseline remains frozen before any product candidate is published; any native failure or fixture repair must remain explicit.

## Allowed implementation

Only the private CancellableHandler cell may change. Preserve public actor/API, synchronous cancellation, ordered snapshots and original ownership. Synchronize the optional read/write, retain the removed value while locked, then release captured user state after unlocking. Services/SDK/Go/Heart/Journal and Package.swift remain unchanged.

The exact path audit, missing GCP registrations and bare-repository limitations are retained in ownership-scope.json. This is an isolated source lane; native cache use needs a separate fresh lease/admission after the callback-lifetime packet is sealed.
