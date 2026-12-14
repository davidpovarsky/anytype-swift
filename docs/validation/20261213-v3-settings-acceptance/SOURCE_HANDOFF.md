# Original Settings route for combined-host acceptance

## Source correction

Base: 127cc9b7a883cc26642394d94c4a669249200e88.
Branch: codex/chatgpt-wave15-v3-ayala-settings-acceptance-20261213.

PR5 moved the engine selector into the original Settings. The main acceptance
helper still waited for it at the root and then required it to remain visible
after selecting Any. The real sheet now dismisses before the switch, making
both assumptions invalid.

NativeApplicationUnderTest.launch() now opens the original SpaceHub Settings
Button (returning through the original Back action when needed), selects the
actual Any menu item and requires the selector sheet to disappear. It then
requires one of the existing native account, backup, Space, library or editor
controls to be visible and the inactive Heart controls to be absent. An actual
cold reopen already showing Any does not repeat the switch.

The original SpaceHub Settings Button gains its localized accessibility label
and a stable identifier on both existing OS branches. The original Back
Button gains a stable identifier. These five product modifier lines change no
visible layout, action, native ownership, storage or permission.

The existing 60-second startup, 60-second readiness, 15-second menu and
60-second transition budgets are preserved. Navigation and selector readiness
share the readiness deadline; sheet dismissal and native readiness share the
transition deadline. The Debug disclosure guard is byte-exact.

## Checks performed on GCP

- git diff --check: PASS.
- All 28 original test methods and all original code outside the changed helper
  prefix: byte-exact before/after comparison PASS.
- The entire original strict empty-Heart disclosure guard and following
  fixtures/tests: byte-exact PASS.
- Historical Tools/PinkhaDualEngineRuntime/native-sharing-dec2-source/NativeLaunchTests.swift:
  unchanged.
- Native source identifiers used for Any transition evidence were read from
  AnyNativeRootView.swift, AnyManagedIdentityEntryView.swift,
  AnyNativeLibraryView.swift and AnyNativeDocumentView.swift.
- Source hashes and preserved budgets: SOURCE_CHECKS.json.

There is no Swift compiler on GCP. Swift parse/typecheck, app build and actual
UI execution for this delta remain NOT_RUN. The separate settings matcher
commit 3ff548a3 passed 5 methods/16 assertions on Mac2 as reported by Shira;
that result does not validate this XCTest helper or product accessibility.

## Original disposable Heart preparation

A fresh combined app defaults to original Heart onboarding, which has no
Settings route. The helper now reports the missing preparation explicitly.
It never creates a substitute account, writes the engine preference, skips
a test or reads private account data. Any native fixtures remain unchanged.

The existing preparation is:

- Source: AnytypeTests/Pinkha/SimulatorAcceptancePreparationTests.swift.
- Suite/method: SimulatorAcceptancePreparationTests/prepareRealUIFixture.
- Required flags: PINKHA_SIMULATOR_ACCEPTANCE_PREPARATION=1 and
  PINKHA_SIMULATOR_UI_DISPOSABLE=1.
- Real local-only account, native Space, Page/source document and Keychain
  readback. No mnemonic is put in the output.
- Fixture: app container
  Library/Application Support/pinkha-simulator-ui27-fixture.json.
- Original caller: Tools/PinkhaSimulatorGate/run_ui27.py, the preparation
  immediately before get_app_container and fixture read.

The existing caller uses:

    preparation = run_selection(
        app, native_configuration, "AnytypeTests", udid,
        ["SimulatorAcceptancePreparationTests/prepareRealUIFixture"],
        {"PINKHA_SIMULATOR_ACCEPTANCE_PREPARATION": "1",
         "PINKHA_SIMULATOR_UI_DISPOSABLE": "1"},
        device_evidence / "preparation", "prepare-" + kind
    )

Its original run_selection creates the bound xctestrun, invokes
xcodebuild test-without-building with
-only-testing:AnytypeTests/SimulatorAcceptancePreparationTests, retains raw
xcresult and requires exactly one passing named method with zero failures
and skips. Run this only through the parent's qualified current native
products and owned disposable simulator; old fixed source/run receipts do
not qualify a new binary.

The unchanged empty-Heart Debug alert guard refuses loaded-account or
unrelated alerts. Therefore the original preparation by itself is not a
claim that a particular Debug cold launch is admitted. That exact launch
and the resulting app configuration remain part of real acceptance.

## Remaining gates and rollback

Shira owns the original current app, native/facade compilation, original
preparation, UI runner build, physical device evidence and release. Rebuild
the main NativeApp UI source; do not retarget historical Tools snapshots or
relax their source-hash contracts. Hanlin active-only strip, HE/EN, iPad/iPhone,
dark/light, orientation and full-product/TestFlight gates remain open.

Rollback: revert this scoped source commit, preserving its parent and the
separate deferred-settings lifetime fix.
