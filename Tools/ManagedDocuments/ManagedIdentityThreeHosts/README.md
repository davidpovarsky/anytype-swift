# Managed identity in three signed hosts

This is a narrow **acceptance packet**, not a second identity service, a replacement
native owner, a build/signing controller, or a completed three-app result.

Current status: the source audit is complete; Python syntax and the single fixture-only
preflight boundary test passed on Google at source
47b7c78490604658d79aa4adb7e4efec528dfc8a; the exact log/receipt are in Evidence/. The Swift host helper has not
been compiled or run. Actual signed-bundle inventory, common-group selection,
three-host recovery and cross-device iCloud replication remain separate open
gates. The sole Apple runner owns any future compilation and execution.

## The concrete remaining configuration gate

The real Keychain provider already accepts an explicit access group, keeps its
versioned credential/tombstone in protected storage, and fails closed on errors.
A nil group is app-specific and does not qualify sharing across three bundle IDs.
Using the same service string alone does not supply access.

The source audit at the exact pins in source-audit.json found:

| Host | Audited declared bundle/configuration | Audited declared group |
| --- | --- | --- |
| Pinkha | io.pinkha.anynative.dev; explicit ManagedInterop build | group.io.pinkha.notebook.managed-experiment |
| Notebook | com.davidpovarsky.NotebookHebrew; AppStore or Simulator setting | group.com.davidpovarsky.NotebookHebrew |
| Otzaria iOS | com.davidpovarsky.chavrusatext; declared team NA6HPWARQ2 | group.com.davidpovarsky.chavrusatext, group.com.davidpovarsky.itorah, group.com.itorah.shared |
| Otzaria macOS | com.Drn.maktabah / .debug; declared team Q37L5CJ4ZG | group.com.Drn.maktabah; Direct configuration declares a TeamIdentifierPrefix form |

Notebook's checked-in default team and default App Group are empty and can be
overridden by its existing local build configuration. These are **source
declarations**, not proof of the entitlements or team in any installed app.
There is no observed single approved group across all three in this inventory.

Apple includes registered App Groups in an app's effective Keychain access
groups. A registered group can therefore be passed directly as kSecAttrAccessGroup.
Do not invent a Team ID prefix rewrite. The actual signed entitlement and the
approved group registration must agree. Apple's shared-Keychain guidance also
requires the apps to belong to the same developer team. On macOS the original
provider already uses the data-protection Keychain and synchronizable items.

References:

- https://developer.apple.com/documentation/Security/sharing-access-to-keychain-items-among-a-collection-of-apps
- https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.application-groups
- https://developer.apple.com/documentation/bundleresources/entitlements/keychain-access-groups

PRO01 and PRO03 must select/reuse the approved common configuration through the
PRO02 coordinator. This packet changes no consumer entitlements, provisioning,
certificates, teams, Keychain permissions or original encrypted onboarding.

## Evidence already accepted, and its limit

The three original hosted identity methods passed on the d527 native runtime:
interrupted enrollment resumes the same account, legacy credentials still
decode, and the original owner restores from the real protected provider after
the device cache is lost while retirement remains fail closed. Their provider
used **nil accessGroup inside one hosted bundle**. That evidence proves neither
cross-bundle visibility nor cross-device replication and is not rerun here.

The separate original-process acceptance driver checks actual OS exit and
fresh-process restoration with a private provider. Its result cannot substitute
for these three signed hosts either.

Identity binding includes provider, namespace, native network, account and
derivation index. It does not grant Space membership. After account restoration,
the existing owner must still open the intended original Space under its actual
ACL and shared document contract. Retiring a recovery record does not revoke
already-open native sessions or Space ACLs.

## 1. Inspect the actual signed apps, without changing them

inspect_signed_hosts.py is read-only with respect to apps and system state. It
runs codesign verification, reads signed entitlements and Info metadata, and
optionally decodes the existing embedded profile. It never builds, signs,
installs a profile, unlocks a Keychain, reads a credential or launches an app.

Provide a bounded JSON file with this schema, replacing every placeholder with
the actual coordinator-approved values and exact built-app paths:

```json
{
  "schema": "pinkha-managed-identity-signed-host-input/1",
  "runID": "<fresh canonical lowercase UUID>",
  "platform": "macOS",
  "expectedTeamID": "<existing approved 10-character team>",
  "accessGroup": "<same effective group in all three signed apps>",
  "hosts": [
    {"role": "pinkha", "app": "<actual Pinkha.app>", "bundleID": "<actual ID>", "sourceCommit": "<40 hex>"},
    {"role": "notebook", "app": "<actual Notebook.app>", "bundleID": "<actual ID>", "sourceCommit": "<40 hex>"},
    {"role": "otzaria", "app": "<actual Otzaria.app>", "bundleID": "<actual ID>", "sourceCommit": "<40 hex>"}
  ]
}
```

The optional fourth row has role excludedReader and a distinct actually signed
bundle from the same approved team without the shared group. No new entitlement
or forged signature is used to create a negative control.

The Apple owner runs:

```sh
python3 Tools/ManagedDocuments/ManagedIdentityThreeHosts/inspect_signed_hosts.py \
  --configuration /Users/m1/validation/<run>/signed-host-input.json \
  --receipt /Users/m1/validation/<run>/signed-host-preflight.json
```

The output path must be fresh. The script records exact executable, Info,
entitlements, signature metadata and profile hashes. It validates three distinct
actual bundle IDs, the same actual non-ad-hoc signing team, physical-platform
metadata, exact common-group admission and optional excluded-group absence.
A decoded embedded profile is recorded as decoded metadata, not an independent
CMS trust assertion; the operating system still enforces actual Keychain access.

SIGNED_BUNDLES_ELIGIBLE means this preflight passed. It does not mean a Keychain
operation, native restoration, device replication or three-app UI test ran.
Declared sourceCommit values must also be linked to the build receipts by the
runner; codesign is not a source-control provenance oracle.

Use the exact installed development payload. App Store thinning, encryption,
resigning, replacing a binary, or changing entitlements invalidates the matching
executable/signature receipt and requires a fresh preflight.

## 2. Run the helper inside the original applications

The new Foundation-only package product is ManagedIdentityThreeHostAcceptance.
It depends only on the original PinkhaManagedIdentity package and Apple
Foundation/CryptoKit/Security. It has no executable, UI, network client, content
database, engine constructor or replacement provider.

For each actual host, the consumer owner provides one small debug-only hook.
Construct Configuration with the preflight's actual bundle ID and executable
SHA-256, the preflight receipt SHA-256, the same fresh run UUID and explicit
group, and the network ID obtained from that host's already-started original
native owner. The helper checks Bundle.main and hashes its running executable
before and after operations. It refuses Simulator execution for this signed
platform gate.

The service and namespace match the existing managedInterop convention:

- service: io.itorah.managed.recovery.<lowercase run UUID>
- namespace: io.itorah.managed.<lowercase run UUID>

A fresh run uses synthetic accounts only. Never substitute an existing user's
account or reuse the run UUID after enrollment/retirement. Present the normal
plaintext-content and protected-recovery disclosures; pass both explicit
choices to Configuration.consent. There is no default consent.

Pinkha's callback uses its **existing** AnyNativeApplication instance:

```swift
let result = try await ManagedIdentityThreeHostProbe.enroll(configuration, consent: consent) {
    scope, consent, concreteKeychainProvider in
    let actual = try await existingApplication.managedIdentityScope(namespace: scope.namespace)
    guard actual == scope else { throw AnyManagedIdentityError.wrongNetwork }
    let native = try await existingApplication.createManagedAccount(
        scope: actual, consent: consent, recovery: concreteKeychainProvider)
    return .init(accountID: native.account.id, actualNetworkID: actual.networkID,
                 recoveryReceipt: native.recovery)
}
```

The exact public binding is transferred in the **nonsecret receipt**. Notebook
and Otzaria call restore with that binding from a freshly launched host process
using their original owner and their own fresh synthetic local native directory
and private device cache. For a host using AnyNativeApplication, the callback is:

```swift
let result = try await ManagedIdentityThreeHostProbe.restore(
    configuration, binding: originalBinding, consent: consent) {
    binding, consent, concreteKeychainProvider in
    let actual = try await existingApplication.managedIdentityScope(namespace: binding.scope.namespace)
    guard actual == binding.scope else { throw AnyManagedIdentityError.wrongNetwork }
    let native = try await existingApplication.restoreManagedAccount(
        accountID: binding.accountID, scope: actual,
        consent: consent, recovery: concreteKeychainProvider)
    return .init(accountID: native.account.id, actualNetworkID: actual.networkID,
                 recoveryReceipt: native.recovery)
}
```

A Foundation host with a different original owner supplies its approved equivalent
native-authentication callback. Do not import Pinkha's complete UI just to run
this gate, start an extra engine, return an already-open account, or turn a
provider-only read into a native-authentication claim. Review the exact callback
source and retain its build/launch evidence. The helper labels the native account
as original-owner-reported; the callback is not an independent hardware attestation.

Run the hosts sequentially where the original shared directory lease requires
one active owner. Drain/stop each owner through its existing lifecycle before
the next launch. No native account or recovery material crosses argv, environment,
plain files, log messages or receipts. No secret-derived hash is emitted.

## 3. Collect the narrow acceptance evidence

The Apple/integration owner should retain:

1. The preflight/input hashes, three source/build receipts, exact platform,
   launch/exit records, and actual running-bundle identities.
2. One Pinkha enrollment receipt and Notebook/Otzaria restoration receipts for
   the same run, provider, network, account, derivation index and recordID.
   Compare all binding fields, not just displayed account text.
3. Each host's original native account result plus a fresh protected-provider
   readback. A missing Keychain item or generic unavailable error is a failure,
   not proof of successful sharing.
4. Optionally, excludedReader refusal between fresh entitled positive reads of
   the same still-active record. errSecItemNotFound and errSecMissingEntitlement
   are recorded as specific refusals; refusal alone does not diagnose ACLs.
5. After all positive checks, one explicit revokeRecovery call by the Pinkha
   leader and observeRevoked in all three. Each must observe the original
   provider's exact retained tombstone. Missing/locked/unavailable is not accepted.
   Test a new restore after retiring any existing native owner; do not equate
   provider retirement with revocation of an already-active native session.

Receipt fields are public binding/provenance only. provesCrossDeviceReplication
and provesNativeSpaceACLRevocation are always false. The original provider
receipt remains protectedProviderReadback.

On an ambiguous enrollment failure, preserve the original owner's pending
account/vault and retry that same account through completeManagedRecovery.
Do not call this helper's fresh enroll again to manufacture a second identity.
On any failure, drain the original owner and retain its synthetic native/journal
evidence plus public phase/account/record IDs. Do not print the credential or
delete the only recoverable pending state. Success cleanup is limited to the
coordinator-owned synthetic local directories; keep the provider tombstone.

## Separate remaining gates

Three signed hosts on one device can prove local shared-Keychain access and
native identity continuity. A **second real device**, signed with the approved
group and independently restored from the synchronizable provider, is necessary
to observe cross-device recovery. No local ACK, entitlement, synchronizable flag,
backup file or same-process restart proves iCloud has replicated the credential.

Original Space permission checks, foreign native account denial, Space ACL
revocation, three-application document/editor acceptance and source synchronization
are separate gates owned by the shared SDK and PRO03 integration. This packet
does not mark any of them complete.

## Focused source verification

The only Python test is SignedHostAdmissionTests.test_admission_boundaries.
It uses explicitly synthetic metadata fixtures to check acceptance/refusal of
App Group versus Keychain-group grants, distinct bundles, actual team, signature,
platform, unexpanded entitlement and the excluded reader. It never invokes
codesign, Keychain, native runtime or Apple tools. Do not label its success as a
real signed-host result. Swift compilation and real platform execution remain
NOT_RUN until the sole Apple owner records them.
