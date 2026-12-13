# Current V3 Release input seam — source only

## Outcome and scope

This adds two importable input functions. It does not change or activate the
historical owner Release runner, its validators or its templates. No Mac command,
signing operation, archive, export, upload or new readiness claim was performed.
The current App remains `c821f0c60a640cb2f6e8771919edcc700461caa9`; the UI remains
`c0480dad97545594ac4c92a7f2afd57c6e562b66`; the App's SDK contract remains
`58a3ade7353cc083263124730e246560eeb14daa`.

`Tools/OwnerRelease/v3_current_inputs.py` is an input seam, not a new release
dispatcher. It has no CLI, no automatic activation and no call to archive,
export, signing helpers, profile installation or ASC. The companion plan has
`ready=false`, `runnable=false` and null actual receipt references. These values
are not placeholders that may be changed without the corresponding evidence.

## Concrete incompatibilities in the existing route

| Existing code | Actual restriction | Current V3 consequence |
| --- | --- | --- |
| `release_application_inputs.Application.__init__` | Original Common/context/helper and accepted Application custody; exactly 78 resolved pins | Current committed lock has 80 pins. Changing the integer cannot supply the missing current provenance. |
| `run_owner_release.main` | Only `packages-v1` or `application-v1`; loads the entire original Application input module by SHA | A new current input binding is intentionally not accepted by the historical runner. |
| `current_ui.validate_terminal_build` | Signed `Debug-Anytype`, `build-for-testing`, generic iOS Simulator, exact original flags | Current App/UI BFT is a functional input prerequisite, not a device Archive or distribution-signing proof. |
| `run_owner_release.admission` | Original accepted product proof, complete Root qualification, all actual acceptance receipts and exact source followers | A V3 input receipt cannot be relabeled as the historical Common proof or a complete Release qualification. |
| `owner_signing.verify` | Strict default requires verified owner groups and an authoritative profile evidence run | In App c821, `owner-signing.json` still says `PENDING_APPLE_GRANT` and its profile evidence is null. The original strict call must refuse. |

The current `Package.resolved` is 21,317 bytes, SHA256
`3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9`,
and contains 80 pins. This was observed from the exact c821 Git blob; it does not
claim a new device resolution. The current owner declaration is 770 bytes,
SHA256 `5af50c83629bbf718a64642045ac40680a302a74543ed55dcd0bba4d6752ef0f`.
No Mac Keychain, Apple portal, installed profile or ASC state was inspected.

The original profile contract additionally requires, for every target, the exact
`application-identifier`, team identifier and `get-task-allow=false`. Main also
requires production push, Multicast, Communication Notifications, the native
and shared groups, and both `applinks:invite-stage.any.coop` and
`applinks:invite.any.coop`. Share and Notification require the native group;
Widget has no group requirement in the original `required_entitlements`.
Original `profile_check` also verifies each exact UUID/name/team, iOS platform,
current creation/expiry interval, App Store kind (no device list or enterprise
grant), and inclusion of the existing distribution certificate. Signed code
later must match the complete expected entitlement dictionary exactly.

`profile_evidence_run_id` is a numeric run identity in the existing owner
declaration. A local SSH observation, timestamp, process ID or registration
audit is not a qualifying CI run. If no actual grant-qualification run exists,
the original strict verifier remains blocked. Supporting a current local
receipt would require an explicit successor contract that validates the actual
bound CMS/grant evidence; no ID substitution or strict-default bypass is added
by this seam.

Discovery used the current `Tools` tree, reachable history for OwnerRelease and
V3 Release paths, release-named refs, and current source references to
`owner_signing`/`release_contracts`. No suitable existing V3 adapter was found in
the available repository history. Historical copies under `docs/pinkha-wave3`
remain historical. This is not a claim about inaccessible external histories.

## Prepared APIs

### `admit_current_inputs`

Inputs are the actual frozen App source path, the exact c048 `current_ui.py`, a
whole-file pin for a real current admission JSON, and a fresh protected output
root. The admission must contain the actual successful App and UI rows,
descriptor and full SDK/Heart before/after receipts, actual toolchain and live
resource limits. Failed or incomplete BFT attempts are refused before Products.

The function calls the entire unchanged `current_ui.execute(...,
admission_only=True)`. This retains its actual producer/command/environment and
tracked-source checks, original SDK/Heart inventory and producer binding, both
`admit_build` calls, real product inventories and private clones, descriptor
binding, codesign checks, original SDK `--check`, toolchain/runtime inspection,
resource guard, product integrity and physical group closure. It creates no
simulator and runs no tests. No validation body, constant, allowance or status
is replaced.

On actual success it can write only
`CURRENT_DEBUG_INPUTS_ADMITTED_RELEASE_NOT_QUALIFIED`, with `ready=false`,
`sourceAcceptanceComplete=false`, `archiveSigningAcceptance=false` and
`testFlightProcessingAccepted=false`. The proof pins the actual original current
admission and its terminal result. It produces no historical Common contract.

This is a future Release input checkpoint. It is **not** an extra prerequisite
for the four normal UI configurations: their actual execution already includes
the same admission. Do not schedule another clone/hash operation merely to
acquire a redundant receipt. The release owner can decide when a fresh input
checkpoint is necessary after the actual tests and resource handoff.

### `check_original_owner_contract`

This separate function takes a pinned actual owner request and uses whole
original `release_contracts.ready_request`, `owner_signing.verify` with its
strict default, source entitlement checks and exact manual export-options
checks. The original inactive request fails immediately. It never sets the
request's `ready`, changes the grant declaration or supplies a profile run ID.

Its limited successful result is
`ORIGINAL_DECLARATIONS_CHECKED_NOT_RELEASE_QUALIFIED`. It does not qualify source
followers, decode/validate current CMS profiles, inspect Keychain signatures,
or prove a device archive. The original runner must still perform all those
checks. A Release checkout can contain the original narrowly approved signing
followers only after the original complete source-delta verification; merely
passing this declaration check does not establish that verification.

## Explicit remaining owner-runner integration

The next executable Release successor needs an explicit current input mode.
It must consume this distinct V3 binding and actual current acceptance
qualification rather than spoofing the old accepted Common dictionaries. That
successor is not implemented or dispatched in this source-only task.

The following existing original operations remain mandatory:

1. Qualify the actual current App tests and four UI configurations at their
   exact source/product/fixture identities. Source inspection and BFT alone do
   not supply that qualification. Required other product/SDK scopes remain the
   release owner's explicit acceptance inputs.
2. Retain a full current source snapshot and use original
   `validate_source_delta` for any exact approved signing/control/evidence
   followers. Product changes need fresh product qualification. Do not exclude
   tracked Dependencies from source proof.
3. Bind the existing real Apple grant, final four-target owner decision,
   installed App Store CMS profiles, certificate, app groups, Multicast and
   entitlements. Preserve `owner_signing.verify` and all original
   `ready_request`, `profile_check`, `entitlement_check` and export checks.
4. Replace neither the old graph proof nor its pins in place. The current input
   mode needs actual 80-pin device resolution and before/after checkout proof,
   exact unchanged committed lock, physical SDK58/Heart checks and original
   package approval checks. Debug's lock alone does not prove this phase.
5. Use the existing owner command transport, finite resource/deadline checks,
   original protected signing session and locks, actual Xcode 27.2 device
   toolchain observation, original Archive command, source/input checks before
   and after, and all bundle/binary/entitlement/IPA verification.
6. Use the original separate ASC validation, fresh duplicate-build check,
   upload/prior-phase binding and internal TestFlight processing/group gates.
   Upload success is not processing completion or device acceptance.

All current source control pins are explicit. Original `owner_signing.py` is
3,510 bytes / SHA256
`9676deff98252a367a15c0bbcb27e335889d8834ca75b657ba391df9824a5b40`;
original `release_contracts.py` is 41,331 bytes / SHA256
`73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59`;
current UI API is 66,732 bytes / SHA256
`b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88`.
Each module is compiled only from the exact bytes just hashed, without a second
loader read. The App and UI Git objects remain part of the binding.

## Source verification performed

Only local syntax, unchanged-control hashes, inactive-plan shape and original
inactive-request refusal are checked for this addition. Native execution,
functional acceptance, profile/signature qualification, archive and TestFlight
remain NOT_RUN for this seam. The four actual Stage1 configurations regain
priority as soon as the current App build is available.
