# Preserve the original created object when setting Home does not return success

Base: `127cc9b7a883cc26642394d94c4a669249200e88`.

## Product behavior

The original `HomepagePickerService` creates an object and then calls the
original workspace `setHomepage` operation. Previously, a failure in the second
call discarded the `ObjectDetails` already returned by creation. The caller
could only report a completely unknown creation outcome.

The service now throws `HomepageCreationFailure` at that specific second
boundary. It retains the original request Space, the complete returned object,
and the underlying error. Creation failures still propagate unchanged. The
normal successful object return, original three choices, all creation
arguments, and the Widgets path remain unchanged. The default service
initializer still resolves the same two original Factory services; optional
dependency injection lets the actual service be exercised by its App tests.

The original picker keeps this partial information separate from
`actualResult`. A matching, nonempty object from the exact raw Space receives
the notice that creation returned but the Home setting was not confirmed.
Foreign, empty, or canonically equivalent but byte-different Space returns do
not receive that qualified notice. Neither path publishes `homepageSet`, opens
the object, repeats creation, writes Widgets, or cancels the original operation.

The original Home coordinator retains the partial object through actual sheet
dismissal by the one admitted presentation identity. The completion slot closes
when the operation settles or its partial return is recorded. An unadmitted,
foreign, duplicate, or already-settled callback cannot replace that record or
reclassify a successful result. No new navigation path or persistence writer
is introduced.

## Source scope and preservation

Four original product files change: the homepage service and its protocol,
the original picker model, and the original Home coordinator model. Their
public service method signatures are retained. No SDK, package manifest, lock,
Xcode project, test plan, engine selection, Hanlin surface, layout, or original
navigation body changes.

The 33 original picker tests and 40 original coordinator tests retain their
complete method bodies. Twelve methods are added:

- Five exercise the actual `HomepagePickerService` with controlled original
  service dependencies: all three choices, creation failure, failure after
  creation, cancellation after creation, and Widgets failure.
- Three exercise the actual picker model: partial response retention without
  another mutation, retirement, and raw Space/object qualification.
- Four exercise the actual coordinator: late partial response after dismissal,
  unadmitted/foreign callback rejection, closing without success/navigation,
  and protection of a result already settled successfully.

The existing exception register prefix is preserved; this change adds one
appendix only.

## Validation and required acceptance

Source comparison and `git diff --check` pass. All 73 existing Home test method
bodies are byte-identical to the base. These are source checks, not Swift or
runtime results.

Run the original App XCTest target with these three class selectors:

- `AnytypeTests/HomepagePickerServiceOutcomeTests` — 5 methods.
- `AnytypeTests/HomepageCreateOperationLifetimeTests` — 36 methods.
- `AnytypeTests/HomeWidgetsHomepagePresentationLifetimeTests` — 44 methods.

All 85 methods, App compilation, mounted UI, Hebrew/RTL, iPhone/iPad, and
release acceptance remain NOT_RUN for this source candidate. The actual
original UI must also retain its three choices, close behavior, original
navigation after complete success, and no new navigation after partial failure.

## Remaining producer gap

This closes the loss of an object that the original create call already
returned. The record lasts for the current picker/coordinator lifetime.
It is not durable recovery, an outcome query, rollback proof, idempotence,
an account lease, or permission to retry.

A create call that itself throws may still have mutated the native store.
A setHomepage call that throws may still have changed Home. Recovery after
coordinator destruction, application restart, or another session still needs
the original producer's authoritative outcome/identity contract and remains
OPEN. A local snapshot or a reopened picker does not establish that outcome.
