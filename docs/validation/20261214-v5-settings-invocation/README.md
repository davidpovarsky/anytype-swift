# Settings profile: account retirement before original RPC admission

Source baseline: 9cbc7c558a4a2b65585a67e3e62c7bf97127bd12. This adds three App-hosted component cases in a separate fixture; it changes no product implementation. The original eight SettingsProfileWriteLifetimeTests remain byte-identical (SHA256 76b7a04c4a478ac0c6a469a940458d9d1827c97a496d5fbec990bc87d6849088).

The test starts the original SettingsViewModel with a real, isolated AccountManager and the same finite storage/notification boundaries as the existing eight cases. Its ObjectActionsServiceProtocol fixture records service entry, suspends on a bounded-owned gate, then calls the original Invocation for ObjectSetDetails. Only the synchronous Lib.ServiceObjectSetDetails body is replaced by a thread-safe recorder returning the original response type. No native middleware transport or user account data is invoked.

The public BundledDetails.name case maps to the original name key and protobuf string value. Other cases are rejected. No Services-internal key/value helper or new production API is used. Testable ProtobufMessages access is required solely for the existing internal Invocation initializer. A genuine Debug App build must prove this access before any runtime acceptance; no build settings are changed here.

Cases:
- Current account: a held service call resumes through original prepare/begin and records exactly one effect for the original profile and original Unicode bytes, even when the visible name changes while held.
- Replacement account after service entry: exactly one original service entry, zero synchronous middleware effects, original retired rejection.
- Account away and back after service entry: the original lifetime generation remains retired, zero effects, original retired rejection.

The gate opens both after normal completion and after a thrown failure. Each task is joined through the existing TaskLocal completion pattern with a five-second deadline. The original eight fixtures are not edited. Global InvocationSettings.handler, task binding, admission, middleware dispatch and original error handling are not replaced. Rejection therefore retains the original nonfatal assertion logger (and existing enterprise assertion-alert behavior where configured).

## Evidence and limits

Peer source review by Gilad read the full fixture, SettingsViewModel, AccountManager, Invocation, ObjectActionsServiceProtocol and BundledDetails mapping and returned SOURCE_CLEAR at exact fixture SHA f782de540bb197d4afa149c02e85ae5f3a64a4b75a171a8253b2969d14e56023. Root's earlier review caught the inaccessible Services internals; the retained new fixture uses the public name case instead.

Compile: NOT_RUN. Native tests: NOT_RUN. No PASS or baseline failure is inferred from source review. The intended acceptance is a fresh source-bound App-hosted invocation component run together with the unchanged original eight cases; this does not replace full App, real account/native Heart, UI, signing or release acceptance. Source-only fixture delivery is ready for normal development merge by Shira.
