# Managed identity recovery v1

This downstream package adds an explicit, protected recovery route for the
original native Any account. It creates no document store or native runtime.
AnyNativeApplication continues to own authentication, account changes, session
draining, and Space authorization.

## Native flow

1. Present the managed-content disclosure (the content server can read managed
   documents) and the protected identity recovery disclosure.
2. Create AnyManagedIdentityConsent for the shared namespace, the actual native
   network ID and the selected provider identifier. The choice is explicit.
3. Call createManagedAccount on the existing AnyNativeApplication. The original
   native authentication creates the identity, saves it to the existing
   device-only vault, and still requires backup.
4. The managed path stores a versioned immutable record in the independent
   protected recovery provider, reads it back, compares exact bytes, then saves
   the verified binding in the local vault. Only then is document access enabled.
   It never invokes or hides the manual phrase acknowledgement.
5. On a replacement local cache, call restoreManagedAccount with the expected
   account ID and the same scope. The recovered signing material goes through
   the original authenticate operation. The actual derived account, derivation
   index and runtime network must match. connectSpace still checks current ACL
   and creates the original AnyApplicationSession.

completeManagedRecovery retries the same saved/pending identity after a
provider, cancellation or local-vault failure. It does not generate another
account when a recovery record is absent. Normal createAccount/restoreAccount
and the original encrypted-content path retain their backup behavior.

## Provider and authority

AnyManagedKeychainIdentityRecovery uses a separate service with
kSecAttrSynchronizable=true and kSecAttrAccessibleAfterFirstUnlock. The local
credential cache remains AfterFirstUnlockThisDeviceOnly and nonsynchronizable.
Across applications, all hosts must be signed with the same real keychain
access-group entitlement and configured for the same provider namespace.
The provider fails on missing entitlements; there is no weaker fallback.
The namespace and binding hash are routing metadata, not authentication.

The protected record is immutable. Exact retries are accepted, replacement
secrets are rejected, and revocation stores a secret-free tombstone. A late
enrollment retry cannot silently recreate a revoked record. Revoking recovery
does not revoke an already-held native signing key or Space membership; those
remain native account/device and ACL operations. Encoded credentials are limited
to 12 KiB and complete protected records to 16 KiB, including JSON escaping.
Validation rejects oversized frames before a provider can persist them.

Managed and pending-managed credentials cannot use the generic phrase display,
manual phrase acknowledgement or saved-account removal APIs. The explicit
forgetManagedAccount operation removes only an inactive device cache after a
fresh exact protected-provider readback; it preserves the provider and native
store. Missing, revoked or mismatched recovery blocks removal. This is local
cache management, not proof of a remote backup or a content deletion operation.

Every receipt explicitly means protectedProviderReadback.
provesCrossDeviceReplication is always false: SecItemAdd/readback does not prove
iCloud has propagated a record to another device. Actual second-device
synchronization and recovery must be accepted separately with the real intended
signing entitlements and Apple account. No real user credential is migrated by
tests or by loading this package.

## Existing Apple contracts

- https://developer.apple.com/documentation/security/ksecattrsynchronizable
- https://developer.apple.com/documentation/security/ksecattraccessible
- https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains

Synchronizable items cannot use ThisDeviceOnly accessibility. Sharing requires
a common Keychain Access Groups entitlement; an App Group path by itself does
not authorize keychain access. The macOS provider explicitly selects the data
protection keychain.

## Acceptance

The package tests cover explicit consent, exact bytes including Unicode
normalization differences, independent readback, provider/account/scope
mismatch, immutable replay, retained revocation and unknown versions. Eight
original cases passed in package-tests-r1; the added escaped-byte limit case
passed separately in package-bounds-r2. The original cases' below-limit inputs
and accepted behavior are unchanged, so their receipts are reused.
AnyManagedIdentityNativeTests exercises actual protected provider recovery after
removing only a synthetic device-only cache, then reopens the original native
account/Space/document and checks the ordinary phrase guard. Its execution
receipt is owned by the original hosted native test lane. Package-only tests do
not satisfy that native gate or a physical second-device gate.
