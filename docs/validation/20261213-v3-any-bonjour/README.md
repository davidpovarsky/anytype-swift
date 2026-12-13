# Any iOS discovery through the original Bonjour host

## Source candidate, not native acceptance

Noga under Shira, 2026-12-13. App parent: `c821f0c60a640cb2f6e8771919edcc700461caa9`. Native parent: `75d80ae8e6246b8313dbf5f10270a7a621618efe`; native candidate: `16c5d90bd3393dd19eac8e6f1a69875ea12e45d1`, tree `12119f50833c54dc13e5e153b1a98f901771f393`.

The selected current native artifact is the verified unified Heart + Any library. Its exact 49d source was recovered and checked: 5,133 original files, 92,867,688 bytes, no missing or different files. Heart already installs its system Bonjour proxy. Any's original SDK exposes `SetDriverFactory`, but no caller exists in that complete source, so Any selects the raw mDNS driver. The source map was published separately as `a68cd6d4a4046d2722acadbd9254a7564ce61b9a`.

This candidate connects that existing SDK extension point to the existing application DNS-SD implementation. It requires a newly generated **common** native artifact. The current 49d binary cannot compile the new `MobileDiscovery*` interfaces and `MobileSetDiscoveryProxy` call. No live App checkout, installed SDK, native framework, simulator, entitlement, release flag or accepted receipt was changed by this work.

## Product changes

The native candidate contains five changed paths. A small standard-library package owns a paired original Announce/Browse session, forwards the original instance name, service type and port, and forwards found/lost/error callbacks. It waits for native Close and in-flight callbacks before returning. Cancellation before a late Open, independent account/session lifetimes, and restart ownership are explicit. The mobile adapter uses the SDK's original driver factory, without editing the SDK itself. On iOS it installs the factory before startup and rejects a missing host through the original start error path, so no raw fallback can be mistaken for a successful host installation. Other platforms retain their original default behavior unless a host explicitly calls the new installer.

The App candidate adds a gomobile boundary adapter and a factory that creates a separate original `BonjourDiscoveryService` for every Any session. It does not borrow Heart's singleton or replace Heart's observer. Each session marks itself closed synchronously; a MainActor startup still waiting in the queue cannot reopen it. Native Close drains the original DNS-SD queue and removes the session's lifecycle observers. The original Bonjour engine, DNSServiceClient, scheduler, resolver and peer connection code are unchanged.

The fixed Any service is `_any._tcp`. The existing `_anytype._tcp` and `_pulse._tcp` declarations remain, and `_any._tcp` is added to `NSBonjourServices`. The original Any announcement has no application TXT payload. The original Any SDK consumes IPv4 peer results with its UDP4 transport; the adapter retains that behavior. The original Bonjour engine continues handling interface-specific DNS-SD callbacks and address aggregation. This does not claim new IPv6 transport parity or arbitrary service browsing.

The original application bootstrap installs the Any host independently of the Heart branch. A failed installation remains an explicit error, and the native iOS startup guard rejects the missing host. The existing Heart release discovery flag, feature selection, native account authority and Global P2P settings are untouched.

## Source and review evidence

- `native/Pinkha_Native_Any_Bonjour.bundle` is the real five-path Git commit, with prerequisite `75d80ae8e6246b8313dbf5f10270a7a621618efe`.
- `native/NATIVE-SOURCE-INVENTORY.json` is a complete source inventory of 5,136 files: 5,131 unchanged original files, two existing start files with a three-line host guard each, and three new implementation/test files. It is **not** an activated producer request or a historical acceptance manifest.
- `native/NATIVE.patch` is the exact parent-to-candidate source diff.
- `native/PUBLICATION.json` records exact native postimages and Git identities.
- `SOURCE_CHECKS.json` records the App source delta, complete original register prefix, protected package/lock/native selection inputs and PinkhaKit conservation.
- Ayala read the Go driver, original SDK callbacks/supervisor and mobile adapter. Her nil-callback finding was fixed before publication. She also read the App bridge, owned host/lifetime, service queue, original engine, bootstrap, Info and four tests. Both reviews were **SOURCE_CLEAR in the stated scope**, with no compiler, native or device claim.

Fresh upstream develop was observed as `0279aeecd250132be946f815311cc5dad3a794f6` on 2026-12-13. That observation is not a whole-tree adoption or an assertion that current downstream preimages equal upstream. The exact reviewed preimages are the App parent and the complete original native source above.

## Tests actually run

The product core package was tested on GCP with the hash-verified official Go 1.27.4 linux/amd64 toolchain. The actual command was `go test -race -count=1 -timeout=15s -v .`, with `GO111MODULE=off`, `GOWORK=off`, `GOTOOLCHAIN=local` and a private Go cache, in `any/internal/platformdiscovery`.

Attempt02: **13 tests passed, race detector enabled, exit 0, 6.465 seconds**, unchanged source before/after and empty owned process group. The original stdout, stderr and result are retained in `portable/core-test-attempt02/`. RESULT SHA256: `2fb52b06db85f5eee78887323d577bfa49fcfd29a2dff14cb89059834f2f477d`.

This is standard-library product-core execution only. The SDK mobile adapter, gomobile-generated ABI, Apple library, App and LAN behavior were not executed. Attempt01's stdout is not promoted to a successful completed run because the parent wait receipt was unavailable; the properly captured Attempt02 is the execution claim.

Four new App methods exercise the actual owned host/session with a recording original service seam. All four are **NOT_RUN**:

1. `AnyBonjourDiscoveryLifetimeTests.closeBeforeMainActorStartupPreventsLateRegistration`
2. `AnyBonjourDiscoveryLifetimeTests.closeAfterStartupStopsExactlyOnceAndRetiresObserver`
3. `AnyBonjourDiscoveryLifetimeTests.separateSessionsDoNotReplaceOrCloseEachOthersObserver`
4. `AnyBonjourDiscoveryLifetimeTests.rejectsArbitraryBrowsingAndInvalidAnnouncementsBeforeOpeningService`

## Required integration and acceptance

The next artifact must retain the complete original Heart + Any source and all original custom exports, add this discovery bridge, and include the actual matching SQC Heart source exporting `ServiceAccountGlobalP2PSet`. SQC commit `ab7b3e69e00ce8595e4287d3a8d09ce0b000a839` adds an unconditional Swift invocation of that symbol, which the selected 49d library and exact native parent lack. A changed Libraryfile or a Heart-only nightly binary does not resolve that common-library obligation. See `NATIVE_PRODUCER.md` for the verified original producer, its exact command and the source-binding work required for a successor.

Acceptance must establish actual generated Objective-C/Swift interface names and call signatures, both ARM64 simulator/device slices, original and added symbols, one Go runtime, no dependency/API loss, and an integrated App build. Run the four App methods and the preserved original Bonjour engine tests on that exact source/artifact. Then test real physical-device local-network permission denial/retry, foreground/background, account/Space/engine replacement, cancellation/drain, browsing/registration/removal and actual peer data synchronization in both engines. Use disposable original account/Space fixtures and verify data readback; discovery alone is not sync parity.

The current 49d artifact still uses raw multicast, and the current Main provisioning profile still lacks its required multicast grant. This source candidate does not remove that entitlement, bypass the gate, enable a release no-op, or claim that a future architecture is already accepted. The existing Release local-discovery disable flag remains an explicit product-parity gap until a separately verified functional configuration is integrated.

Rollback is the ordinary revert of this isolated App candidate and its new native source commit. There is no schema, database, user-data or credential migration.
