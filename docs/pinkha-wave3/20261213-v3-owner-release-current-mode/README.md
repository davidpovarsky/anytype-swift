# Current V3 inputs for the original owner Release phases

Status: **source-only successor; inactive; no Archive, signing, device or ASC execution**.

This explicit `application-v3` mode supplies actual current Pinkha inputs to the
existing owner Release operations. The old `packages-v1` and
`application-v1`/Common modes, templates and source files remain byte-exact. The
current App must descend from `c821f0c60a640cb2f6e8771919edcc700461caa9`; its actual
App, UI and SDK revisions come from retained, same-source receipts. This is not
a new Common receipt and does not relabel a Debug product as a Release archive.

The standing owner authorization covers implementation and the intended
Release work. These templates remain `ready=false` because the required current
product, resource and Apple evidence is incomplete. No additional owner
permission is requested by this source change.

## Why the separate input mode is necessary

The original `release_application_inputs.py` requires a historical 78-remote
graph and historical Common/application component pins. Current c821 has a
committed 80-remote lock, current before/after producer source inventories,
separate original SDK/Heart receipts, managed `mac-storage` compiler provenance
and the current V3 UI admission API. None can truthfully be represented by the
older Common identity.

The complete original graph verifier itself accepts an explicitly selected
graph. The new mode supplies the actual 80-pin lock and observed local package
map to that verifier, then reuses its complete checkout validation after device
resolution and after Archive. It also supplies the actual simulator compiler
observation to the original device-toolchain method. No package revision,
installer, schema or fixture is replaced to make those checks pass.

Two concrete additional source differences were found during this work:

| Actual observation | New explicit handling |
| --- | --- |
| The managed App compiler uses `-clonedSourcePackagesDirPath /Users/m1/caches/managed/sources/<actual-job-key>`, not a directory named `SourcePackages`. | `ActualAppPackageDirectory` maps only the two original helper queries, `SourcePackages/workspace-state.json` and `SourcePackages/checkouts`, to that observed physical root. All original workspace/lock/Git/cleanliness checks still run. No symlink or copied checkout is created. |
| `git ls-tree -r` of c821 contains 36,816 regular, 88 executable and 26 symlink entries. The old Release snapshot rejects mode `120000`. | The V3 snapshot retains all 36,930 entries. Regular snapshots are checked against the original function. For links, the full Git object is the original link text; the code verifies that text, SHA-1 blob, SHA-256, mode, stable `lstat`, physical parent and an in-root relative target. It never dereferences a link for its content proof. |

The 26 current links include module-source aliases and historical component-test
aliases. A source snapshot does not claim that a dangling historical alias was
compiled. Actual App, native, UI and Archive acceptance remain separate.

## Original controls retained

| Original control | Whole SHA-256 | Role in this mode |
| --- | --- | --- |
| `Tools/OwnerRelease/run_owner_release.py` | `2124a8bd0b835e05e7872c0b0d30e8adae1565e59608610dbcee8ceee0ddf1a7` | Original process owner adapter, disk/deadline/command bounds, locks, phase body, resolve, archive, export, bundle/IPA checks and ASC flow. |
| `Tools/OwnerRelease/release_contracts.py` | `73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59` | Original readiness, owner, entitlement, CMS, source-follower, physical inventory, settings and IPA contracts. |
| `Tools/OwnerRelease/release_application_inputs.py` | `12e5128b926870453fc34097185aa6d16d7c8e82d33deadaf0a40f44cfe45fb2` | Whole original `retain`, `checkouts`, `actual_toolchain` and `public_approvals` methods. Its historical Common constructor is not invoked. |
| `Tools/PinkhaHostedAcceptance/application_inputs.py` | `f005662be106c377b2c28df25854b45469fb52226b04b4ea9339d905c315cf74` | Original `graph_rows` and complete `ApplicationInputs.checkouts`. |
| `Tools/MiniApps/owner_signing.py` | `9676deff98252a367a15c0bbcb27e335889d8834ca75b657ba391df9824a5b40` | Original configuration, group, declaration and upstream configuration integrity checks. |
| `Tools/OwnerRelease/asc_internal_delivery.py` | `0b5ca37ee27a3621861db5753adbb00f389b7d957fac9a7198084c0038e923ed` | Original processing/internal-group delivery and parent/IPA/binding admission. |
| Original 73bb process owner | `73bb6a4f6dde58faa723c38fddd322b6a6ff356fbbee44ecdeb949a77d358e1a` | The single owner of invoked phase commands and their original cleanup. |
| `Tools/PinkhaV3UIAcceptance/current_ui.py` | `b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88` | Original current App/UI pairing, terminal producer, environment, source, dependencies, product inventory, descriptor, signature and SDK admission. |

`project_original_phase` executes the complete original `run_phase` body. Its
only textual change is the recorded source-mode label. Four helper bindings are
explicit: current input admission; original preflight plus actual local CMS
proof binding; original build-settings verification plus the original-LAN
setting gate; and the complete V3 source snapshot with Git symlink support.
All other phase helpers, including Archive/export/IPA/ASC and source input maps,
remain the original function objects. The selected and original whole phase
body hashes are retained in the phase receipt.

## Activation contract and actual evidence

`request.v3.inactive.json` is a shape template, not a queued job. Its owner,
source, profiles, qualifications, products, output and memory budget are
deliberately unresolved. Its original `ready_request` fails before creating
output, acquiring an owner lock or launching a child command.

`product-inputs.v3.inactive.json` has schema
`pinkha-v3-owner-release-product-inputs-v1`. Its exact top-level fields are:

| Field | Required actual content |
| --- | --- |
| `ready` | True only in a separately prepared, complete current input contract. The committed template is false. |
| `sourceRoot`, `sourceCommit`, `uiSourceCommit`, `sdkRevision` | Actual physical frozen App checkout and full Git identities. The App must be clean; the UI must preserve App ancestry and pass the original current pairing scope. |
| `appBuild` | Original current App build row: process, successful terminal result, original BFT log, producer code/environment, before/after source inventories, post-BFT product inventory and actual generated xctestrun descriptor. Failed or interrupted builds cannot be admitted. |
| `dependencies` | The exact original `sdk` and `heart` rows, each with before/after/receipt pins. The original current physical verifier and producer-result binding must pass. |
| `sdkQualification` | Root's actual original-installer/check/physical-return/sealed-native qualification, bound by the producer's frozen `sdkQualificationBindingSHA256`, marker, revision and complete inventory count. Original receipt files must remain readable and exact. |
| `producerToolchain` | The actual `pinkha-v3-actual-toolchain-before-build-v1` capture. Both producer process and terminal result must bind the same pin. |
| `acceptance` | Actual original App174 results and all four actual Stage1 configuration results, described below. |

A pin is the complete actual `{path, bytes, sha256}` reference. Basenames are not
substitutes for identity. Pins must remain physically readable and match the
original bytes. A new candidate needs its own actual proof; historical d2/3be
UI builds do not qualify c048/c821 or a later App.

### Current native and UI receipts

`acceptance.native` contains one or more distinct group rows with pins for
`admission`, `result`, `plan` and the whole reviewed `controller`. Together they
must cover exactly `app71`, `home88`, `settings5` and `creation10`, totaling 174
existing App methods. The current App174 controller is pinned to
`3cb8351c71472beeb2da8bef3ea53f7702816206ea3c12b586656b81a43d2bb1`.
Its actual plan/source/build/dependencies must match; every selected group,
physical return and original closure must pass. There is no zero-test success
or inferred compiler result.

`acceptance.ui` must contain these four distinct keys:

- `iphone-en-light`
- `iphone-he-dark`
- `ipad-en-light`
- `ipad-he-dark`

Each row pins its actual admission, result and the whole b7c current controller.
The admission must select exactly the four original Stage1 methods and the
matching family/language/appearance. The original preparation and UI results
must both pass with complete physical cleanup. Actual App/UI revisions,
producer rows and dependencies must be identical to this product contract.
These receipts expressly keep `releaseAccepted=false`; their genuine Debug
scope is a prerequisite, not a Release claim.

### Frozen compiler capture

The before-build toolchain receipt must use schema
`pinkha-v3-actual-toolchain-before-build-v1`, source identity, the frozen SDK
qualification SHA and `capturePhase=BEFORE_POPEN`. Its ordered capture times
must precede the actual producer start. Exactly these genuine successful
commands are required, with retained stdout/stderr pins and matching text:

1. `/usr/bin/xcodebuild -version`
2. `/usr/bin/xcrun --find swiftc`
3. `/usr/bin/xcrun swiftc --version`

The two recorded executable pins must still match the actual xcodebuild and
Swift compiler in the selected Xcode directory. The whole original device
method subsequently observes Xcode, `swift`, `swiftc`, all selected tool paths,
the physical iPhoneOS SDK and existing public package approvals again. It
compares the actual compiler strings; no historical compiler output is
invented. The original Xcode 27.2/27B52 and Swift contract remains unchanged.

### Root qualification and full product scope

`rootQualification` must have schema
`pinkha-v3-owner-release-qualification-v1`, status
`QUALIFIED_FOR_OWNER_RELEASE`, the product contract SHA, qualified App commit,
`sourceAcceptanceComplete=true`, and empty `unmetGates` and `waivers`.
It binds the exact Release source, complete effective SDK/native inputs,
native environment, producer `sourceAfter` snapshot, owner-decision receipt
and all original acceptance pins. `approvedReleaseSourceFollowers` must pass
the unchanged original source-follower verifier. File/link modes cannot change
between the accepted App and selected Release source.

`fullProductParityQualification` is an additional exact pin with schema
`pinkha-v3-full-product-parity-qualification-v1`, status
`QUALIFIED_CURRENT_FULL_PRODUCT_SCOPE`, the same App and Release source,
`disabledOriginalFeatures=[]`, `waivers=[]`,
`localPeerDiscoveryScope="enabled-original-LAN"` and nonempty actual original
acceptance receipt pins. These are also bound by the Root qualification. This
is current source/product-scope admission; it cannot itself establish an
Archive or physical-device runtime result.

The current c821 `Release-MiniAppsOwner` configuration has
`PINKHA_DISABLE_LOCAL_PEER_DISCOVERY=YES`. Its Info.plist selects
`PinkhaDisabledLocalDiscovery`, and authentication also asks Heart to disable
local network synchronization. It therefore cannot be described as the complete
original product merely because Archive compiles. No flag or entitlement is
changed by this adapter. Before Archive, the original build-settings command
must produce the genuine main setting `PINKHA_DISABLE_LOCAL_PEER_DISCOVERY=NO`
after the product/source owners have resolved and qualified that gap.

## Explicit local Apple proof, without a fabricated CI identity

The old owner verifier's default grant route remains unchanged. It requires
`VERIFIED_OWNER_GROUPS` and an authoritative numeric CI evidence run ID.
Current c821 instead declares `PENDING_APPLE_GRANT`, with a null run ID. A
direct normal-m1 pinned-SSH observation is not a CI run.

This new mode requires an explicit `ownerProof.kind`:
`existing-pinned-ssh-current-cms-v1`. Its `qualification` must be a complete
successful same-App `pinkha-v3-current-apple-profile-qualification-v1` receipt:
actual normal-m1 pinned-SSH execution; `githubRunID=null`; exact original
profile-check source SHA; no source or profile mutation; actual existing
distribution identity; all four original CMS checks passing; exact profile
pins, complete actual entitlements, certificate fingerprints and original
`profile_check` summaries. Every original required grant is checked again
using the unchanged original `required_entitlements` and `permits` functions.

The Release checkout must also contain a committed,
Root-approved `Tools/OwnerRelease/current-owner-local-proof.json` sidecar:

```json
{
  "schema": "pinkha-v3-local-owner-proof-source-v1",
  "kind": "existing-pinned-ssh-current-cms-v1",
  "qualifiedAppCommit": "the actual fully qualified App commit",
  "qualification": "the complete actual successful local CMS receipt pin",
  "owner": "the exact four-target owner declaration from that receipt",
  "originalProfileCheckSHA256": "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"
}
```

The strings describing actual values above are documentation, not an activation
file. No sidecar containing a fabricated success is created in this change.

Only after the complete actual local grant is bound does this new mode call
the original `owner_signing.verify(..., require_profile_grants=False)` for its
declaration/configuration checks. The false argument selects those checks
because the explicit local proof has no CI run ID; it is not the grant gate.
The new grant validation above and the mandatory fresh original CMS preflight
both remain required. The latter unlocks the existing original signing session,
observes the real identity and decodes each installed CMS through the original
commands. Its summaries, full entitlements and certificate fingerprints must
match the qualified actual receipt before any resolver/Archive command.
No source status, profile, entitlement, capability or private key is rewritten.

### Observed blockers retained

The actual local CMS receipt from 2026-12-13 18:38:30 UTC is 8,445 bytes with
SHA `c50edbd821762646278c82cecb5710207a55e09c56f85b4efe77e78246f44ed0`.
It deliberately reports `passed=false`: the Main profile does not grant
Multicast. Its associated-domains grant is scalar `"*"`; the unchanged
original 73ba verifier also rejects that against the required array. This mode
does not repair or relax that verifier.

Shira's actual original Apple GET refresh at 19:05:30 UTC (12,041 bytes,
`bee85d039285f55fe432ee706fc3adfa0b47ea1c2db8e3ec2aa369c04ceb6c29`)
reported the same installed Main CMS and no Multicast capability or new
profile. Its existing TestFlight build remains historical. That report is
attributed to Shira's read; this source work performs no Apple/Mac request and
does not establish current V3 delivery. Any narrow verifier correction must be
a separately reviewed source successor with its own evidence. The real missing
Multicast grant remains a distinct blocker.

## Original device, Archive, export and ASC operations

After the new current intake passes, the complete original phase does the
following under the same original 73bb command owner and locks:

1. Exact source/owner/private signing-session and four-profile preflight.
2. Genuine device dependency resolution with the current committed lock and
   complete original checkout verification. Resolver lock mutation is fatal.
3. Original existing public macro/plugin approval checks, original effective
   device build-settings verification and the explicit full-product LAN gate.
4. Original manual `Release-MiniAppsOwner` generic iOS arm64 Archive command,
   original post-Archive checkout/approval checks and complete source/input
   before/after verification.
5. Original archive signature, certificate, platform, entitlement, embedded-CMS
   and inventory checks; original manual export and safe IPA extraction;
   complete original exported-code and entitlement comparison.
6. For later phases, original prior-phase/IPA/command/cleanup admission,
   validation, fresh no-duplicate build qualification, upload/processing and
   existing internal-group delivery. No public submission or external testing
   route is introduced.

All new semantic fields (`sourceMode`, `toolchain`, `releaseApplication`,
`controls`, `ownerProof`, `productScope`, `v3MemoryLimits`) are mirrored exactly into
`qualifiedProducts.v3Context`. The unchanged original Archive and ASC binding
functions already hash the whole `qualifiedProducts` object. Both therefore
bind the same current semantics and reject cross-phase substitutions without
changing either historical hash implementation. An incomplete or stale mirror
is rejected before native execution.

The SDK receipt can remain byte-exact at its original root, or use the original
explicit four-literal-path relocation contract. The generated package,
metadata and both installation receipts must remain byte-exact. The current
original installer runs under the actual Python >=3.11 capability gate, with
the original `--mode application-v1 --check --application-contract` arguments.

The original aggregate deadline, file/log/member/command/growth bounds,
existing locks, finite command timeouts and ownership cleanup remain active.
The new runner also requires explicit actual RAM floor/RSS budgets and observes
them through the original current memory APIs. Resource reservations must be
prepared from a fresh owner-coordinated observation; the inactive template
allocates nothing. No foreign process, workspace, cache or simulator is stopped
or retired by this mode.

## Source integration and future invocation

Apply only this successor's new `Tools/OwnerRelease` files and this documentation
onto a Release branch based on the accepted App. Do not merge the independent
UI branch wholesale: original source-follower rules allow owner signing,
OwnerRelease controls and `docs/pinkha-wave3` evidence, not unrelated Stage1
Swift changes. The UI commit remains a separately pinned acceptance input.

The future explicit entry point is:

```text
actual capable Python -B Tools/OwnerRelease/run_v3_owner_release.py
  --original-source actual-frozen-qualified-App-checkout
  --request actual-reviewed-current-phase-request.json
  --request-sha256 actual-whole-request-SHA256
```

Those are input roles, not an executable deployment command. Prepare actual
paths, resources, profiles, owner/source followers and completed acceptance
before making a separate ready request. The first operation remains the
unchanged readiness check. The runner produces the original phase receipt
schema with explicit `sourceMode=application-v3`, retained original/current
controls, input-admission proof, phase projection, original command outcomes,
physical cleanup and current product integrity. Each phase's result conveys
only its original actual acceptance scope.

## Focused source verification

The local portable suite passed **11/11 in 1.992 seconds** before publication.
It used the whole original pinned modules, the actual c821 80-pin lock and the
actual failed CMS receipt. It tested complete phase preservation, Archive/ASC
binding parity and stale mirrors, inactive CLI refusal before output, inactive
product refusal, failed CMS rejection, full graph mutations, the closed managed
package path mapping, regular snapshot equality and actual local Git link
custody/drift/escape behavior. The symlink test reproduced the old snapshot's
rejection before the current explicit link path passed.

Root's source review accepted the bounded local-owner-proof/admission/preflight
connection and identified a missing semantic binding for `v3MemoryLimits`.
That field is now included in the mirrored context. A new focused case checks
both memory values: changing either with a stale mirror is rejected; explicitly
updating the mirror changes both original Archive/ASC binding hashes equally.
The three affected binding controls passed in **0.225 seconds** after this
change. The suite now contains 12 distinct controls; the original 11-result
run and this focused successor run are recorded separately, without claiming
that the full suite or any Mac phase ran a second time.

Noga completed an independent source review of the final mode
`09a31b79073a533831f0105ae82ac178c82cfed8d537bee9a0e43c96292832c6`
and runner `f16e322ba383949ef6609969ee374689f24f662dff0e318ab9ce5645a3cb12c6`.
She compared the current graph adapter with the complete original checkout
method, checked the two closed package-path projections and relative local
package mapping, and compared the reused actual-toolchain and public-approval
bodies with their originals. She also reviewed the phase projection,
`application_mode` wiring and explicit Git-link custody. She found no concrete
blocking source issue in that scope. Her result is **SOURCE_CLEAR**, not native
execution or activation. Root's separate review covers the explicit local CMS
proof/admission/preflight and the corrected memory binding. Both reviews retain
the actual missing Main grant and the current disabled-LAN product gap.

The executable source and both inactive templates were published without
modifying any old file in commit
`f789e8dd8be4a874cc1f563ab244edbad8907405`, parent
`c5ccfee24fe155b7e44e2dc1d3fa298f78575415`. The remote branch readback matched the
new commit and the worktree was clean. This later peer-review record is a
documentation-only follower; it does not change those executable bytes.

```text
python3 -B Tools/OwnerRelease/tests/test_v3_release_mode.py
  --original-source exact-original-App-source
  --failed-apple-proof actual-retained-current-apple-profile-qualification-1838.json
  -v
```

The optional failed-proof argument checks that known actual failure by its
whole SHA; omitting it uses a clearly synthetic failed-claim unit input.
Temporary local Git fixtures are not product receipts. These controls establish
source behavior only. They do not establish a Mac compiler, full App, native,
UI, physical-device, Archive, signature or ASC pass.
