# Deferred Settings request account and native lifetime fence

Base: `0aa686549de73e285c40c1ef8793a58d97b45ab7` (PR5).

## Source finding and resulting behavior

A Settings action is queued until its originating sheet actually dismisses.
The original request matcher checked the engine, scene and host generation.
That generation changed only when an engine transition began. It did not
invalidate a pending request before Heart account transitions, and the Any
request was not bound to the actual native presentation's account/Space
lifetime. A delayed dismissal could therefore consume an older intent after
an intervening account or native-owner transition.

The candidate binds Heart requests to the exact current native account bytes
and invalidates the host generation before the original Heart account-change
barrier. Observed Heart account/Space identity changes also invalidate it.
Any requests capture a generation retained by the existing native root owner.
The original account/Space operation entry, join and suspension paths revoke
that generation synchronously. The facade only forwards this metadata.
A missing or replaced native generation rejects an Any request, including a
return to the same account after an intervening transition.

No native permissions, stores, protocol, credentials, source reads, engine
selection policy or UI layout are added. The existing actual-dismissal routing
and migration-source revalidation remain in place. All three product paths are
downstream-owned components.

## Validation

- Existing request tests retain engine/scene/host-generation coverage.
- Added cases cover changed/closed Heart account, byte-exact account identity,
  Heart generation replacement, missing/replaced Any lifetime, and unbound Any.
- The focused script `Scripts/validation/check_pinkha_settings_scope.py` uses
  the exact production declarations and the original five XCTest method bodies
  (16 assertions). It provides no UIKit/native/device acceptance.
- GCP has no Swift compiler. Source diff checks and Python AST validation are
  the only checks completed in that environment. Root owns the single Apple
  compiler/native validation; no duplicate Mac job is launched by this worker.

Required integration checks remain the changed native module/facade/app
typecheck, original XCTest target, actual Settings dismissal across account and
Space changes, both engine directions, and the original P0 UI/release gates.

## Separate open capability

Any external Hanlin bridge still needs an account- and document-bound adapter
for the actual Any native source. The Heart bridge owner validates the Heart
account and UIKit editor. Reusing that hidden owner for Any Settings would
misrepresent its native scope. This patch does not claim that capability.
