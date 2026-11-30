# Inactive owner Release signing candidate

Status: **source proposal complete; execution blocked**. Base: `1030aa6a230a510c6b351bf9fa377fd6804064f7` (`98a7ca440005d422bf571596f46c55a109584772`). Root reports the signing trees unchanged at `ff1f16d0e980db7eeeb73f403f52e56879765fe5`. No live project, configuration, map, entitlement, Apple resource, certificate, keychain, profile, ref, or workflow has changed.

## What is concrete

The candidate whole project changes only four existing **Release-MiniAppsOwner** target blocks. It changes Automatic to Manual and binds their six profile-selector fields. The candidate export plist replaces the **MyTeam** placeholder with the observed owner team, gives all four bundle-to-profile mappings, pins the existing Distribution identity, selects local export, and disables export-time version/build rewriting. The original `app-store` spelling is retained; installed Xcode help remains the authority before any activation.

Seven complete forward/reverse splices reproduce both whole original files. All **32 other App build configurations** are exact, including every original configuration and all Debug-MiniAppsOwner blocks. The original verifier's **24 App + 8 acceptance-project** protected-configuration digests still match. Original entitlements, source capabilities, bundle variables, build phases, targets, scheme, default Release-Nightly ArchiveAction, and current marketing/build values are preserved.

These are **candidate afterimages**, not files installed at their live repository paths. There is no executable release dispatcher in this packet.

## Supplied identity and exact observed mapping

Existing identity: **Apple Distribution: David Povarsky (NA6HPWARQ2)**; SHA-1 **644940FCF25D1730DBD1BF7596AEBA7229E2B8FD**. Existing candidate ASC record: **Pinkha Notes / 6839398256 / io.anytype.app.NA6HPWARQ2**. This does not select the owner's final bundle.

| Target | Bundle suffix after io.anytype.app.NA6HPWARQ2 | Observed profile UUID | Current qualification |
| --- | --- | --- | --- |
| Anytype | none | 0A466CDF-7A7E-4153-A179-F4EE2F61385D | **Blocked**: required Multicast absent; exact profile absent at two checked installation paths |
| AnytypeShareExtension | .AnytypeShareExtension | 87260B2C-E4A1-4282-B22F-05A21BED7B07 | Current literal entitlement requirements covered at the retained observation |
| AnytypeNotificationServiceExtension | .AnytypeNotificationExtension | E4EED30F-DD96-4CDD-BE87-C7A0F5444403 | Current literal entitlement requirements covered at the retained observation |
| AnytypeWidgetExtension | .homewidget | 96311b3b-ceb3-461d-9f28-b343ca780c75 | Current literal entitlement requirements covered at the retained observation |

The main UUID is intentionally the **observed blocked candidate**, never a purported future grant. Both main entries in the project and export plist must follow a newly qualified, correctly installed Multicast-capable profile before activation. No source capability may be dropped to make this profile fit. Share and Notification retain their native app group; Widget retains its original no-requested-group scope.

Fresh authority is readiness review **518abbf38672821b07e1bad65bad5504ceaddab1**, sanitized originals **254f2f09f7f76acc8128e10aab6c3485f53eb547**, and handoff **e75ad8ff7e240659265c50c227949116a66f2cf5**. These bind actual November 30 01:11:49–01:13:26 observations. This packet does not replay them.

## Reused paths and deliberate remaining wiring

- `Tools/MiniApps/owner_signing.py` (**76d7873f015e8bc4f242a3499c8a7c27a1713066**) remains the original source/group/configuration gate. Signed qualification must call `verify(...)` with its default requirement for an authoritative profile grant.
- `Tools/MiniApps/owner-signing.json` (**c6df224ea7bacc3665a2f70475e081ed22ecb394**) is still **PENDING_APPLE_GRANT** with no profile evidence run. It is not relabeled by this candidate.
- `Config/Signing/AnytypeOwner.entitlements` remains unchanged, including Multicast and the literal **development** APS value. Require **production** in the actual signed Archive and the exported IPA. No conversion is assumed; a mismatch stops the phase.
- The original Anytype scheme is reusable with explicit `-configuration Release-MiniAppsOwner`. Its default archive action is Release-Nightly and must not silently decide the owner release.
- Existing `xcodebuild archive`, `xcodebuild -exportArchive ... -exportOptionsPlist ...`, and the strict Apple-anchor/TeamOU `codesign` command are recorded in the inactive plan. Actual installed export keys must be captured before use, as Apple's [TN2339](https://developer.apple.com/library/archive/technotes/tn2339/) directs.
- The existing protected signing helpers and pinned SSH/m1 context are retained. The historical real signing probe establishes only that context, not current application signing success.
- No repository-qualified whole owner Archive/IPA receipt controller or current installed-version Apple validation command was found. This is an **explicit remaining orchestration binding**, not an invented successful validator. The plan requires Root to bind the existing process owner, resource admission, accepted source/product tuple, actual supported validation arguments, and all original custody/closure records.

The upstream `fastlane/FastfileDeploy` and `.github/workflows/release_build.yaml` are preserved and excluded from this owner invocation: their current route selects upstream bundle/app identities, force-pushes tags, and uploads. `FastlaneBuildIpa` instead builds an unsigned simulator product; its name is not proof of a distribution IPA.

## Activation prerequisites

The inactive plan leaves the accepted Release SHA/tree, owner final bundle decision, Apple Multicast grant, qualified installed main profile, profile-grant declaration, exact full-App/current-native/generated-Swift/SDK/runtime acceptance, unique version/build, actual resource window, Archive, IPA, Apple validation, upload, and processing receipts **null**.

Archive/IPA verification covers all four bundles and every actual nested code object; exact identifiers/team/certificate/profile, expiry, get-task-allow, effective capabilities, expected extensions, product inventories, source/effective-input provenance, device architectures and dSYM linkage. Exported signatures and entitlements are checked after export as well as in the archive. Preserve all originals and keep source/runtime/physical-device, archive/export, Apple validation, upload and processing results distinct.

No fixed release resource floor or parallel signing system was invented. The existing admitted compiler/signing owner and its real resource/lock/cleanup requirements must be bound when the actual phase is ready.

## Exact map observation

One zero-child read authenticated the already-known 4,676-byte map at `/Users/m1/builds/_preflight/miniapps-owner-signing-20261125T222254Z/verified-release-signing-map.json`, SHA-256 **e3bb406527d152e18b5870fa7f412561eb0f5e716d537ed6af9cce4328a7e3f9**, with unchanged observed metadata. It still has no Anytype export-options entry and explicitly blocks the main candidate. The complete public object and whole original identity are retained; original JSON formatting is not claimed retained. No secret or private profile payload was read.

The first observer failed before file open because macOS rejected its Linux-style RLIMIT_AS setting. That failure, the exact one-line observer correction, the subsequent successful original provider response, and both reader sources remain in `map-observation-custody.json`. No signing/API/device probe ran.

## Acceptance

Source identities, seven whole inverses, ten setting changes, profile-map joins, and original configuration preservation are qualified by in-memory static inspection. **No Xcode parser/build-setting invocation, archive, export, signature, IPA, Apple validation, upload, TestFlight processing, or physical-device acceptance was run.** Root owns integration and any future execution.
