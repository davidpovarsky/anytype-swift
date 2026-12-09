# Original unread-discussion subscription recovery

The original consumer could stop registering permanently after its first subscribe failed. It set `subscriptionStarted` before awaiting the original storage, then discarded the error. An identical participant set was ignored on the next emission; a different set only recalculated an aggregate.

This change stays in `ObjectsWithUnreadDiscussionsSubscription`. Registration becomes acknowledged only after the original storage returns successfully. A later nonempty participant emission can retry the failed request, including an identical set. There is no timer, new RPC implementation, or automatic retry loop. Initial empty participant sets still do not register. Once registered, participant changes still recalculate the original aggregate without subscribing again.

## Original lifecycle

Only one participant consumer is retained. Its UUID identifies publication from that actual start; it is not an account-authority token. Stop retires it and publishes the existing empty snapshot before suspension, cancels and joins that captured participant task, then calls the existing storage unsubscribe. That join includes a registration already issued by the consumer. Duplicate stops join the same cleanup. A new start waits for cleanup, then checks the current state again.

If unsubscribe throws, the original storage can still retain its previous request. The consumer stays empty and refuses replacement until an explicit stop retry succeeds. Original callback generations cannot refill it after retirement. The default constructor resolves the same original builder/provider/participants dependencies in the same order and retains the provider's lifetime.

The original SubscriptionStorage, EventBunch dispatcher, ParticipantsStorage, Login, builder, aggregator, provider, RPC, SDK and data models are unchanged. The existing late-subscriber replay already worked; it is preserved and covered by a successful nonempty replay control.

## Same genuine fixture at both source revisions

A DI-only baseline retains every original runtime method and both original getters. It introduces only the constructor seam required to supply the real storage and controlled upstream boundaries. Candidate and baseline contain the exact same fifteen XCTest method bodies.

The fixture uses the real consumer, SubscriptionStorage, builder, ObjectDetailsStorage, aggregator, Participant/ObjectDetails values and original EventBunch delivery. It controls the existing participants protocol and RPC-facing toggler. Its AsyncStream iterator records the next request after handling the previous item, allowing failed-registration retry checks without scheduler sleeps or calling private product methods. Late-event cases send actual original details events through the dispatcher.

Coverage includes initial emptiness, unchanged and changed-ID recovery, repeated failures, CancellationError recovery, normal ID-set deduplication, full builder routing, counts and ordering, late subscriber replay, late storage events, suspended registration/stop, restart, unsubscribe failure and duplicate start/stop.

Two-second expectations and five-second RPC-hold watchdogs bound fixture work. The two 50 ms inverted observations are bounded overlap observations, not performance evidence or universal scheduling proofs. Fixture-created tasks and RPC watchdogs are retained and joined; the original global dispatcher/subscriber implementation is not replaced or claimed newly qualified.

## Evidence and limits

The normal branch starts from shared `83eac610282470663ef9ae493070ee4576f07d49`. Complete indexed forward/reverse changes and hashes of all 23 original source contracts are retained. The same two production/fixture paths are the only product changes.

Fresh Asana, Git, canonical heartbeat and the original finite three-host audit support the isolated source claim, task `1221304810460926`. All 2,600 observed command groups and original GCP transports/controller closed. All 18 materialized originals matched the shared source. Four materialized copies in broken Git registrations remain UNKNOWN and untouched; missing/bare/truncated discovery and all original producer ownership remain held. Raw registrations and foreign ownership bodies remain private.

**All fifteen XCTest methods, Swift/App build, mounted account/offline behavior and Native acceptance are NOT_RUN.** The source conservation check is Python metadata validation only. No existing native grant is reused. Current Engine allocation is source 64 MiB disk / 256 MiB RAM, Native 0.
