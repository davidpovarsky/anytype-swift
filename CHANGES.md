# Changes

## 2026-12-27 · Shared account session for כתבים

The external bridge used a partial local session model that could accept incomplete records. Pin iTorahAccountKit at 93b94d5e8bfc8f7f72095384255ea3820eef64f6 in the app and package lock, and decode its full ITorahAccountSession on every credential lookup. Keep the explicit shared Keychain access group and the user's linked subject. Never select the first saved account after sign-out or accept an ambiguous, malformed or switched session. No signing, entitlement or screen changes.

## 2026-12-27 · כתבים and external agents

The existing editor bridge had no producer for an authenticated account configuration, and authorized reads stopped after 256 calls. The original iTorah account selection now supplies the current session to the SDK's per-window device credentials. Each new editor generation binds its native account and space before registration. Siri and Shortcuts submit the original alias and arguments to the same live dispatcher. The existing SDK write action can enable standard page creation in that editor through the original Heart journal and native worker. Disconnect retires the grant. Keep native membership, account, document and selection checks, single-use write receipts, read-only default, and the local chat's confirmation flow intact.

Reused the approved visible name from 583383ebac and read continuity with its regression tests from 769d146577. Adapted the activation validation from 02daac40ef and 78d42ba296 to the shared SDK's current device provider. The app name is כתבים in Hebrew and Ktavim in English. Keep the existing bundle, storage, URL and account identifiers. The SDK source receipt pins the verified shared credential provider and its complete producer manifest.
