# Original Library Search navigation — R67

## User behavior

The existing Library has a Search this space action beside its original Recent
Open and Recent Edit actions. It invokes the original PageNavigation.openSearch
entry. SpaceHub remains responsible for current-Space seeding, unified or
fallback search, result navigation and Back.

The original Sidebar and NativeHost are the only production files changed.
Search captures the Sidebar object and Library visit when its real Button is
rendered. The Host checks that captured visit before reading current native
scope. The original account, Space, document, editor model, scene and native
Context remain the authority for admission and dispatch.

Both layouts leave Library after an accepted request. Compact presentation
waits for the exact sheet identity's real onDismiss completion. Wide presentation
requires the original uncovered Context. The same original state makes Recent
and Search mutually exclusive. Dispatch is consumed before calling the existing
Void search callback, including reentrant invocation.

## What the callback establishes

PageNavigation.openSearch returns Void. This continuation records local
dispatch only. It does not infer a search-open, result, completion or close
acknowledgement, and it does not retry automatically. A later explicit Library
reopening creates a new local visit. Native search behavior and permissions
remain those of the original SpaceHub and services.

The existing Recent callback and Host gate bodies remain byte exact; their
private rendered-visit implementation now shares the same original identity
requirements with Search. The original Recent Scope, equality operator, Request,
destination and take behavior remain intact.

## Source verification and fixtures

The frozen four Swift files contain 286,990 bytes. The complete source proof
replays both original consumer chains forward and backward: eight Host spans
and six Sidebar spans. Of 185 prior named functions/initializers, 177 remain
byte exact; the eight changed original spans are identified in full. The
unchanged Scope equality operator is recorded separately from that named
function count.

The two new canonical AnytypeTests fixtures contain 41 methods: 21 navigation
and 20 presentation lifetime methods. They exercise actual production
request/take/dispatch, actual rendered action factories, the original Sidebar
model and the original overlay identity object. Three suspended callback cases
use deterministic continuation arrival and finite release/join cleanup.
All 36 existing Library test bodies and both complete original fixture files
are preserved.

Current source joins use complete retained R66 vectors plus three narrowly
fetched unchanged subtrees. Those reads resolve the original consumer, Context,
traversal and Library fixture identities without claiming a fresh whole-repo
audit. The six original API bodies come from retained complete actual reads at
the fixed base. Four original target configuration bodies remain unchanged;
the scheme references the test plan, which binds the existing AnytypeTests
target. No configuration or producer was edited.

An initial author verifier incorrectly expected the target ID directly in the
scheme. Its failure is retained; the checker alone was corrected to inspect the
real scheme-to-plan-to-target chain. An earlier missing retained subtree vector
was resolved by the focused current tree reads. Neither diagnostic changed
production, fixtures, assertions or configuration.

## Runtime status

Swift parsing, compilation, App test execution, mounted UIKit, native Context
permission outcomes, real search results, device behavior and Native acceptance
are all NOT_RUN. Fixture identities and local callbacks do not substitute for
those original runtime boundaries. Source review and publication evidence are
separate from runtime acceptance.

The full original register prefix is retained with one 2,358-byte R67 appendix.
This isolated author branch does not advance the shared frozen acceptance
candidate. The independent source verdict and actual publication receipt are
separate evidence; a prepared tree is not an actual Git publication.
