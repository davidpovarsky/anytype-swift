# Original Tree subscription recovery

The original TreeSubscriptionManager caches the requested object IDs before the original asynchronous subscribe operation succeeds. The original SubscriptionStorage rethrows RPC failures and retains its prior acknowledged request. Caching the failed request suppresses a later identical request and incorrectly tells the existing caller to await a publication that did not occur.

The candidate commits its existing request cache only after the original storage operation succeeds and returns false on failure. An explicit later call can retry the same IDs; this change does not add an automatic retry loop. Empty requests publish the original empty state only after successful original stop. The existing stopAll reset semantics remain, including the original storage's replay after a failed stop.

A local FIFO continuation gate orders start/update/stop operations at the manager's mutation boundary across storage suspension points. A request cancelled before its turn does not replace the cache. A successful original RPC remains acknowledged even if its caller is cancelled while that RPC completes. The gate does not replace the storage, provider, toggler, dispatcher, RPC or SDK.

## Original behavior and test seam

The DI-only baseline introduces an internal initializer for the real original builder and SubscriptionStorage, plus the exact same fifteen genuine XCTest methods as the candidate. Its start/update/stop method bodies are byte-for-byte original. Default production initialization still resolves the original factories, creates storage with the original builder identity and retains the provider for the manager's lifetime. The candidate differs from that baseline only in the request acknowledgement and local mutation ordering.

The original protocol, full publisher pipeline, supported-object filter, ID-set comparison, builder keys/space forwarding and original stop reset tail remain exact. In particular, this change preserves the existing ID-only deduplication semantics; it does not add cross-space behavior.

## Fifteen original App fixtures

The fixture uses the actual TreeSubscriptionManager, TreeSubscriptionDataBuilder and SubscriptionStorage. It controls only the original RPC-facing SubscriptionTogglerProtocol boundary. Cases cover initial/repeated failure, prior-state retention, ID ordering/space forwarding, restart and publisher replay, empty transitions, cancellation, and suspended start/stop/update ordering. No fake product provider is introduced.

Each deliberately held RPC has a five-second failure deadline. Created request tasks are awaited; deadline tasks are cancelled and awaited on both result and error paths. Expectations have two-second bounds. The 50 ms inverted overlap observation is a finite test scheduling check, not a performance measurement or proof of all possible schedules. The final original RPC sequence, acknowledged IDs and maximum active RPC count are also asserted.

All fifteen methods, the original App target build and mounted product acceptance are **NOT_RUN**. No Swift compiler, native test or Mac invocation was performed for this source change. Baseline pass/fail counts have not been predicted. Any future App execution requires the existing App owner and resource allocation.

## Evidence and ownership

The two whole-source chains contain all five exact forward/reverse operations. The full original Git bodies and both copies of the same fixture are retained. The three-host original ownership observation completed with all 2,611 observed command groups and three transports closed; its bounded unknown registrations and original producer holds remain protected. Only the original manager, new fixture and this documentation are claimed.

Private Asana, heartbeat, registered-worktree and foreign ownership records remain on GCP. The public documentation contains only own safe source evidence and their hash references.
