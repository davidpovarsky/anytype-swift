# Changes

## 2026-12-27 · Verify the selected Hanlin host files

The app's original source lock advanced to 9828bc009 while two file records still described the parent of 3130afd44, before the approved host naming changes. This stopped installation after the SDK verifier passed. Match HanlinExternalMiniAppSession.swift and MiniAppPicker.swift to the Git blob, byte count and SHA-256 at the already selected commit. Check every required original source against that commit in the receipt suite. Keep the original SDK, generated manifest, host UI and all installation checks unchanged.

## 2026-12-27 · Preserve the כתבים host when staging the external bridge

Installing the whole bridge SDK revision conflicted with the app's streaming Markdown revision and used an older inspector that lacks host components. It also omitted the existing MiniApp picker host APIs. Restore the reviewed application receipt at 9828bc009c6bd3d1de4ddbec4f30b329d64e1bf8. After all original checks pass, prepare_sdk.py in application-v1 mode stages a separate ignored Dependencies/Agents/Hanlin tree with only the non-UI HanlinExternalBridge Swift sources from c1e953e679d2ddfccf1612c713bb90f27c55651a. The app and its three local Hanlin consumers now use that single derived package. Preserve the original install, native artifact inventory, picker, inspector and Markdown pins. Both trees are verified on --check.

Run from a fresh checkout before package resolution with both Hanlin revisions present in the sibling clone.

```sh
python3 Tools/Hanlin/prepare_sdk.py --mode application-v1 --application-cache "$PWD/.reports/ktavim-sdk-cache" --source "$PWD/../hanlin-ai"
```

## 2026-12-27 · Shared account session for כתבים

The external bridge used a partial local session model that could accept incomplete records. Pin iTorahAccountKit at 93b94d5e8bfc8f7f72095384255ea3820eef64f6 in the app and package lock, and decode its full ITorahAccountSession on every credential lookup. Keep the explicit shared Keychain access group and the user's linked subject. Never select the first saved account after sign-out or accept an ambiguous, malformed or switched session. No signing, entitlement or screen changes.

## 2026-12-27 · כתבים and external agents

The existing editor bridge had no producer for an authenticated account configuration, and authorized reads stopped after 256 calls. The original iTorah account selection now supplies the current session to the SDK's per-window device credentials. Each new editor generation binds its native account and space before registration. Siri and Shortcuts submit the original alias and arguments to the same live dispatcher. The existing SDK write action can enable standard page creation in that editor through the original Heart journal and native worker. Disconnect retires the grant. Keep native membership, account, document and selection checks, single-use write receipts, read-only default, and the local chat's confirmation flow intact.

Reused the approved visible name from 583383ebac and read continuity with its regression tests from 769d146577. Adapted the activation validation from 02daac40ef and 78d42ba296 to the shared SDK's current device provider. The app name is כתבים in Hebrew and Ktavim in English. Keep the existing bundle, storage, URL and account identifiers. The SDK source receipt pins the verified shared credential provider and its complete producer manifest.

## 2026-12-27 • Signed device enrollment

The account bridge previously supplied an installation label without proof of possession. Use AccountKit 920a9883c9b71efe6d5afc109edfbb921946eb99 to sign the issuer's challenge for the exact live namespace and scene. The same device digest must reach gateway registration. Preserve the app's own active-account checks, consent, dispatcher and unrelated transports. No screen or entitlement changes.

## 2026-12-27 • Use one physical Hanlin definition across Ktavim targets

The Ktavim bridge copied all native modules and the standalone project still selected the original package directly. Project four bridge source replacements over the verified 9828bc009 installation, link unchanged targets and resources to that installation and validate the original inventory and projected links. Both Xcode projects and all three local consumers select the same root. Rerun prepare_sdk.py in application-v1 mode before Xcode resolution. Never edit files through the generated links. Keep the host revision and each package product and module unique. Run `python3 -B Tools/Hanlin/test_prepare_external_bridge.py` with the locked Hanlin Git objects in a sibling clone. An unsigned simulator build remains pending.
