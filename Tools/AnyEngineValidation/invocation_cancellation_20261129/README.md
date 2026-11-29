# Invocation cancellation registration repair

This isolated source change repairs two races in the existing invocation helper:
cancellation before continuation registration and cancellation between continuation
and task registration. The original helper is whole-byte identical to upstream
develop `d857b23ea540be33d6faab4f7a7a1a260ab578c1`.

The replacement records cancellation and terminal completion under one
Foundation NSLock. A cancelled box cannot admit an operation, a late task is
cancelled, and exactly one result owns the waiting continuation. Cancellation
and continuation callbacks run outside the lock. The public function signature
is unchanged.

Eight finite controls use the real helper and internal state transitions.
The same test bodies are available through the normal Swift Testing suite and
a dependency-free standalone entry. The latter compiles only the exact helper
and new test file with the existing Swift compiler; it needs no package fetch,
native framework, simulator or account. The compiler recipe is in
`test-recipe.json`. The old infinite fake-RPC test is retained and excluded.

Source freeze: **all eight controls NOT_RUN**. Root owns the existing Oracle
Swift qualification and any bounded compile/run. A later genuine receipt may
add that result without rewriting this historical source status.

Already-admitted operation/native work remains cooperative. An awaiting
caller's cancellation does not prove that a native RPC has stopped; the original
Invocation completion owner still finishes only after the actual RPC returns.
This source finding is separate from the old T2-L AccountSelect relaunch timeout
and its storage-missing logs.

Base: `80c2111f01ddb16ccce96d2f84c033a1eb1056f0`.
Branch: `codex/chatgpt-wave15-w1-invocation-cancellation-20261129`.
No active source maps, native/generated contracts, W3 account-format work,
persisted accounts or existing test bodies are changed. The exact original
helper, full five-rule inverse, exception append and source contract are retained
here for review and rollback. Normal integration is a separate W3 decision.
