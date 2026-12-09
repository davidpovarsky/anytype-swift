# Original CrossSpaceTypes account lifecycle

Task: 1221306740384039. Product source starts from the fixed shared commit `83eac610282470663ef9ae493070ee4576f07d49`.

## Behavior and original cause

The existing singleton CrossSpaceTypesStorage retains the last full array of type ObjectDetails in AsyncToManyStream. The original stop only awaits SubscriptionStorage.stopSubscription and does not clear that replay. If the next account's subscription fails, a later subscriber can therefore receive the previous account's types. This is a source-demonstrated failure path; no mounted application incident is claimed.

The existing LoginStateService already cancels and drains startup before stopping account services. This change preserves that caller sequence. It also preserves the original vault-wide type query, thirteen selected properties, no-dependency flag, original builder/provider, complete ObjectDetails values and order, 300 ms latest-value throttling and duplicate removal.

The original SubscriptionStorage keeps its cached query when unsubscribe throws. Clearing an array alone would allow a replacement to take the same-query fast path and receive stale storage state. The corrected consumer retains a failed-stop barrier until an explicit successful stop retry. Ordinary registration failure still permits an explicit retry.

## Original component change

The callback captures a consumer generation. Stop retires that generation and clears the consumer replay before its first suspension. It cancels and joins a retained registration before calling the original unsubscribe. Concurrent stop callers share one retained cleanup; a late cleanup waiter cannot retire a newer generation.

A replacement start waits for an in-progress stop, then checks the failure barrier. Cancellation of the registration owner cancels its retained registration and clears this consumer's replay when the owner resumes. A cancellation-insensitive RPC cannot supply a callback from a retired generation. A cancellation after an already committed result is not retroactively undone; the original stop/account drain remains the definitive boundary.

The default initializer keeps builder → provider → storage factory order and the provider's lifetime. An explicit dependency initializer is the only baseline seam. The original protocol, sequence getter and baseline start/stop bodies remain byte-exact. There is no alternate service, provider, dispatcher or generic lifecycle framework.

## Genuine regression fixture

The same fifteen XCTest methods are included in the baseline and candidate. They instantiate the actual CrossSpaceTypesStorage, SubscriptionStorage and ObjectDetailsStorage, and deliver late updates through the original EventBunchSubscribtion/EventsBunch. Only the existing RPC-facing SubscriptionToggler protocol is controlled; a unique fixture subscription identifier preserves all original query fields.

The methods cover initial and current replay; all thirteen query keys and full ordered ObjectDetails; stop clearing both new and attached subscribers; a failed next account; fresh records with the same object ID; explicit registration retry; actual late event delivery; retirement while unsubscribe is suspended; registration-drain ordering; replacement waiting for stop; failed unsubscribe and explicit retry; and cancellation-insensitive registration.

Assertions wait at real RPC/event boundaries. Two-second expectation limits and five-second held-RPC fixture deadlines are retained. Every held operation and observer is released/cancelled and joined. Two 50 ms inverted observations are finite scheduling checks, not proof of every possible interleaving or a performance claim.

## Boundaries and validation status

All fifteen Swift/App methods are **NOT_RUN**. The original AnytypeTests synchronized-folder membership is checked statically; neither test discovery nor compilation nor mounted UI/device execution is asserted. The GCP source-conservation check validates complete bytes, exact forward/reverse edits and original protected contracts only.

An already delivered or downstream-throttled value cannot be retracted by clearing this consumer. The original caller's account shutdown/join remains necessary. Generation checks classify the callback that this consumer registered; they cannot identify the account of an otherwise unlabeled provider event delivered through a newly installed callback. No cross-account atomicity or provider transport guarantee is added.

The ownership read observed 18 exact original physical source copies, no scoped dirty change and no materialized new fixture. Four broken-Git foreign scopes and every missing/bare/limited-discovery row remain held. Only the new isolated consumer branch and these two source paths are claimed; raw ownership records remain private.

Production files outside the claimed pair, all original queries, provider/DI/Login/Auth/RPC/SDK producers, historical failures and retained physical artifacts are unchanged.
