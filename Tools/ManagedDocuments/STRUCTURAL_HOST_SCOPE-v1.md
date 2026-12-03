# Borrowed structural document scope — v1

## Status and ownership

Additive host API over the original `AnyManagedWorkspaceService`,
`AnyApplicationSession`, `AnyStructuralDocumentStore`, and protected
`AnyStructuralIntentJournal`. Source-only until its separately recorded
compilation and native acceptance receipts are joined. This document does not
qualify a native runtime or the original renderer.

The service borrows the existing native client and application owner. The host
passes the structural journal it already opened for that account, network, and
Space. No engine, account session, journal directory, document copy, or credential
is created by this API. The protected creation journal inside the workspace
service and the structural intention journal retain their existing purposes.

## Public surface

```swift
public func withStructuralDocument<Value: Sendable>(
    objectID: String,
    journal: AnyStructuralIntentJournal,
    authorize: @escaping @Sendable () async throws -> Void,
    _ body: @escaping @Sendable (AnyStructuralDocumentStore) async throws -> Value
) async throws -> Value
```

Call this method once for an editor lifetime and keep its body suspended until
the editor closes. The original renderer receives the borrowed store within that
body. Each key operation uses that same store and journal. The body can call
`open()`, explicit `activate()`, explicit `resumePending()`, reconciliation,
keyboard operations, and inverse operations already exposed by the store.
Entering the scope does not activate, resume, retry, or rebase an operation.

The object identifier is the actual managed native object identifier. The
existing logical identity mapping remains the responsibility of the unified
adapter; this scope introduces no alternate identity.

## Admission and authority

Before exposing the store, the service verifies the supplied journal's account
and Space using exact UTF-8 equality, and its network against the original
captured native binding. It keeps a lease from the existing application owner
throughout the body. Authorization validates the lease, captured native account
run, and caller authorization before returning to the request, followed by a
fresh lease validation.

The existing bound managed identity/class route checks the requested object.
It does not read legacy Markdown or editor-row projections, which are correctly
unavailable after the document enters structural mode. The existing public
`AnyStructuralDocumentStore.connect` still performs native structural contract
and capability admission. Its `runtimeQualified` and `keyboardActivated`
requirements are unchanged. An unqualified native runtime remains refused.

Native current reader/writer and signed frontier checks remain authoritative.
Client-side lifetime checks neither grant native access nor replace ACLs.

## Scope retirement and durable acknowledgments

The new `AnyStructuralDocumentStore.revokeAndDrain()` marks the document store
inactive before its first suspension. New operations are refused immediately.
If an operation already entered the original busy gate, retirement waits until
that operation exits. Every existing busy-gated public operation releases drain
waiters from its synchronous defer.

An already received native response is still retained synchronously in the
same original journal before later awaited lease checks. Draining neither
erases an uncertain input nor discards a received acknowledgment. No new public
operation is admitted after retirement starts. A send that already entered may
finish its binding and authorization checks and dispatch while retirement waits;
that admitted operation is drained and its received acknowledgment is retained.
Retained journal inspection remains available through its existing read methods.

The scope drains on successful completion, thrown error, and cancellation
propagated through the original application session. It checks current
authorization again before delivering a successful result. It never revokes
the borrowed application owner or closes the caller's journal. The host must
continue to cancel/finish its editor body when dismissed, and the application
must continue to revoke and drain its owner before stopping or switching its
native runtime.

## Verification boundaries

`ExternalStructuralHostScopeCompileFixture.swift` uses ordinary public imports
to compile the scoped callback, original store open, and awaited retirement.
It is not a native runtime test and is not a UI acceptance result.

Required execution evidence remains separate: actual native admission,
cancellation and late-ACK lifetime behavior, original renderer editing, and
full cross-application acceptance coordinated by PRO-03. Existing native or
renderer receipts are reused only for their unchanged inputs and stated scope.
