# Awaited document editor-mode observation

Status: **SOURCE_ONLY — NOT_COMPILED / NOT_RUN** for this additive slice.
Source base: `be156f4144d41abda9602de7fdc23f4046cda530` (including the original
`8b1f9e68c911bfefac38cafb729dee2066f33b43` Host/SDK scope).
No native, Host, provider, existing observation method or consumer source changes.

## Purpose and public API

The existing content observer calls the legacy native document read. Once the
native document contains structural controls, that old-row route must refuse.
The mode observer gives a host a separate, explicit routing observation that
does not require the unavailable legacy content representation.

~~~swift
try await adapter.observeEditorModes(
    documents: [reference],
    pollingInterval: .seconds(2)
) { observation in
    try await host.handleEditorMode(observation)
}
~~~

The callback uses the existing public `UnifiedDocumentEditorModeObservation`.
Its native frontier, owner generation and start marker are observation DATA.
There are no operation ID or acknowledgement fields, and no document snapshot
or replacement CAS is manufactured.

Each poll invokes the original authenticated `editorMode(reference)` method.
That method validates the full logical document reference and the current
original owner, then uses the bound native mode endpoint. The native global
and bound capability must both exist. An older runtime or a failed/unknown
response is unavailable; it is never inferred to be a legacy document.

## Lifetime and delivery

The observer accepts one to eight distinct references from the adapter's exact
account/workspace/Space mapping. Polling is bounded from 250 milliseconds to
60 seconds, with a two-second default. It delivers the first observation for
each reference, then only changed mode/frontier observations. It retains only
the last observation during the awaited call.

No worker Task, stream, secondary session, storage, journal or automatic retry
is created. Both the native lookup and callback are awaited. A callback may
throw to retire its mount. Cancellation, identity/owner/ACL failure or missing
capability ends observation; a running lookup or callback is joined before the
operation returns, even if it does not immediately cooperate with cancellation.
The observer pins the original owner generation and native start marker.

Keep this entire awaited call inside the existing owner's scoped operation.
Cancel and await it before releasing that owner. After a failure/reconnect,
the host must reacquire and validate its actual owner before explicitly starting
another observation. Do not retain an adapter outside the borrowed callback.

## Capability meaning and editor transitions

`ManagedDocumentsAdapter.capabilities()` describes available runtime methods;
it is not a per-document writer grant or proof that legacy projection is valid
for every document. Existing `nativePollingEvents` describes the existing
content observer. This additive method requires the separate original native
editor-mode contract; it does not add a claim that structural editing or a
particular original renderer has passed product acceptance.

| Observation | Host responsibility |
| --- | --- |
| `legacy` | Use the existing compatible content provider and its current admission checks. The observation grants no save permission. |
| `structural-required` | Invalidate assumptions about legacy content/editing, retain drafts and any uncertain original intention, then explicitly select a qualified original structural provider. |
| Error or cancellation | End this observation and retain unresolved work. Do not reinterpret an unavailable mode as `legacy`. |

A callback does not itself switch editors, close or drain a writer, refresh a
snapshot, dispatch/reconcile a queue, save content, acknowledge a pending write,
or establish peer convergence. Original native guards remain authoritative at
every read and append. Exact historical receipts remain distinct from current
projection outcomes.

Existing `observe(documents:pollingInterval:onChange:)`, `watch`, local changes,
custom native event providers and `UnifiedDocumentChange` remain unchanged.
The content and mode observations are separate contracts; a host must account
for both in its owned lifetime and avoid publishing content over retained drafts.

## Focused source fixtures and verification boundary

Two new SDK component methods are staged:

- `DocumentEditorModeObservationTests/testModeTransitionPreservesReferenceAndNeverReadsLegacyContentOrWrites`
- `DocumentEditorModeObservationTests/testModeObservationJoinsReadAndCallbackAndPropagatesRetirement`

The first exercises deduplicated initial/structural/frontier delivery, exact
reference retention, capability disappearance and foreign-workspace refusal.
Its backend permits only the original identity lookup plus mode DATA; legacy
content and mutation paths are unavailable. The second holds a mode lookup or
callback across cancellation and checks joined completion and callback errors.
`ExternalEditorModeObservationCompileFixture.swift` uses an ordinary public
import to check the API boundary during the next admitted package compilation.

These are protocol/lifetime fixtures, not native signature/ACL evidence or
three-application acceptance. No Apple or native runtime job was dispatched
for this source pin. Earlier accepted observation, native mode and structural
cohorts retain their original inputs and results.
