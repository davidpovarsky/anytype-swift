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
A later retry never creates another native account. The create entry is disabled
while a matching pending account exists, and the native actor independently
rejects another create for that pending scope/provider. If a verified managed
account is rechecked and its provider is unavailable or revoked, the existing
verified local credential is retained; no phrase-backed mode is substituted.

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
manual acknowledgement unchanged. The generic recoveryPhrase and manual backup
acknowledgement APIs reject managed and pending-managed records. Revocation or an
error cannot silently downgrade them into a phrase-backed account. Returning to a
different identity/recovery mode requires a separate explicit migration flow.

The root model's resume, didAuthenticate and execute error path all need the same
pending-marker branch. In particular, the generic secureStorageUnavailable
message for managed enrollment should advise a same-account retry; it should not
tell the user to copy words that this flow has never displayed.

## Device cache retirement

After signing out, call forgetManagedAccount(id:consent:recovery:) to deliberately
remove a managed account's device-only credential cache. The operation independently
reads the protected provider, requires the same binding and secret bytes, rechecks
the local record under the original native owner, removes that exact account cache,
and verifies its absence. A missing, revoked or mismatched provider fails closed;
the cache is retained. No document, Space, provider record or ACL is deleted.
Generic removeSavedAccount rejects managed and pending-managed identities.

This proves recoverability from the protected provider available to this process
at that time. It does not prove that the record is present on another device or
will remain available after loss of the current device. Hosts must preserve that
distinction in their UI and must not relabel the receipt as a cloud-backup ACK.

## Backup and migration boundaries

| Operation | Current capability and limit |
| --- | --- |
| Retry interrupted enrollment | Durable scope/provider intent retains the same native identity; document access stays closed until protected readback succeeds. |
| Restore a cleared local credential cache | Original native authentication recreates the same account; the existing runtime subsequently verifies Space access. The original document store is retained. |
| Enroll an existing saved identity | completeManagedRecovery permits explicit consent for the same native identity. Entry views do not automatically enroll existing accounts or copy real user credentials. |
| Protect recovery material | Independent OS-protected provider with immutable versioned records and retained revocation. Its content is not written to application logs, receipts or document storage. |
| Second-device or disaster recovery | Not established by local Keychain readback. Requires the intended signing/access-group entitlements, Apple account, a second physical device and actual provider replication evidence. |
| Document/assets backup | Owned by the original managed native engine and storage contract, not this identity package. Identity recovery alone does not restore missing document bytes. |
| Reversible content migration | This package neither converts nor deletes content. A host migration must preserve original content, IDs, assets and authorization, verify the target, and expose explicit rollback before source retirement. |
| Change managed recovery back to manual phrase mode | No automatic downgrade. A separate explicit migration flow is required; generic phrase acknowledgement does not perform it. |

## Evidence boundaries

The package's eight focused tests passed on Mac/Swift6.4 with exact input hashes
under Tools/ManagedDocuments/ManagedIdentity/evidence. One added JSON-escape bound
case passed in package-bounds-r2, before provider dispatch; original eight receipts
are reused because their accepted below-limit inputs are unchanged. Original
native-owner, real Keychain, same-account document reopen, safe cache retirement,
legacy decoding and retained managed intent are covered by
AnyManagedIdentityNativeTests in the single owned hosted test lane; report its
actual result separately. These native methods have not yet executed at this
source handoff, due to the original hosted dependency compile gate.

Every recovery receipt is protectedProviderReadback. No receipt proves an iCloud
remote copy or physical-device recovery. Acceptance on a second real signed
device remains a separate gate. All existing tests use synthetic identities and
isolated service/namespace values.
