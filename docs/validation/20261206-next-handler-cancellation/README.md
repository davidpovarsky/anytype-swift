# Private cell candidate — native qualification pending

This branch follows the frozen baseline59a2e5479dc87c33cb21603f97e3993c1769d559. Only the original private CancellableHandler state is synchronized. The removed handler is retained until after unlocking so captured user state may re-enter safely. All seven fixture bodies are byte-identical to the baseline; no original consumer or manifest changed. Baseline and candidate native/TSan results remain **NOT_RUN** until actual admitted execution.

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
