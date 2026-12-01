# Managed identity entry integration

Native source lives in PinkhaAnyNative. Foundation/Security recovery types live
in PinkhaManagedIdentity. The normal createAccount path and its phrase guard
are preserved.

## Explicit configuration

The original managed shared-store executable can derive its scoped configuration:

```swift
let launch = try AnyNativeLaunchConfiguration.current()
let identity = launch.usesSharedStore
    ? try AnyNativeManagedIdentityConfiguration.managedInterop(launch: launch)
    : nil
```

The host forwards this optional configuration to its existing presentation/root
model. It should expose the managed entry only with managedWorkspace enabled.
Production hosts must deliberately supply the same namespace, service and real
keychain access group. They must not infer account ownership from these strings.

After the existing runtime has started, obtain the actual network binding:

```swift
let scope = try await application.managedIdentityScope(namespace: configuration.namespace)
```

Insert AnyManagedIdentityEntryView inside the original account Form. Its
initializer accepts configuration, scope, recoverableAccounts, pendingAccounts,
available, busy, and four callbacks:

- onCreate(AnyManagedIdentityConsent)
- onRestore(String, AnyManagedIdentityConsent)
- onRetry(String, AnyManagedIdentityConsent)
- onRefresh(AnyManagedIdentityConsent)

The view owns only two initially-false consent toggles and native labels/buttons.
All four callbacks must enter the original root model's execute/cancellation
owner. Do not create an extra unmanaged native Task or application instance.

## Actions

- Create: application.createManagedAccount(scope:consent:recovery:).
- Restore: application.restoreManagedAccount(accountID:scope:consent:recovery:).
- Retry: application.completeManagedRecovery(accountID:scope:consent:recovery:).
- Refresh: application.managedRecoveryAccounts(scope:consent:recovery:).

The recovery argument is configuration.recovery. Successful create/restore/retry
returns AnyNativeManagedAccount. Feed receipt.account into the original
didAuthenticate/loadSpaces flow. This leads to the existing account/Space owner
and original editor, not a new presentation or document engine.

## Failed or interrupted enrollment

AnyNativeAccount now distinguishes pendingManagedRecovery (durable intent) from
managedRecovery (verified provider binding). Both optional Codable fields decode
absent from legacy records.

A native identity created for managed onboarding is marked pending before the
first device-only credential save, so cancellation or provider failure retains
the SAME identity and its provider/network scope. The account stays blocked.
A later retry never creates another native account.

When metadata has pendingManagedRecovery:

1. Route to the managed account entry and display that metadata in pendingAccounts.
2. Do not call recoveryPhrase automatically or enter the ordinary phrase screen.
3. Require the same matching namespace/provider and fresh explicit consent to retry.
4. If this host has no matching managed configuration, keep access closed and
   explain that the matching managed recovery provider is unavailable.
5. After a failed managed action, refresh savedAccounts plus pendingRecoveryAccount
   from the original actor so that even a failed local Keychain save has a visible
   same-account retry.

For a normal account without this marker, retain the original backup UI and
manual acknowledgement unchanged. A deliberate manual backup acknowledgement
clears a pending managed intent and does not fabricate a managed-recovery receipt.

The root model's resume, didAuthenticate and execute error path all need the same
pending-marker branch. In particular, the generic secureStorageUnavailable
message for managed enrollment should advise a same-account retry; it should not
tell the user to copy words that this flow has never displayed.

## Evidence boundaries

The package's eight focused tests passed on Mac/Swift6.4 with exact input hashes
under Tools/ManagedDocuments/ManagedIdentity/evidence. Original native-owner,
real Keychain, same-account document reopen, legacy decoding and retained managed
intent are covered by AnyManagedIdentityNativeTests in the single owned hosted
test lane; report its actual result separately.

Every recovery receipt is protectedProviderReadback. No receipt proves an iCloud
remote copy or physical-device recovery. Acceptance on a second real signed
device remains a separate gate. All existing tests use synthetic identities and
isolated service/namespace values.
