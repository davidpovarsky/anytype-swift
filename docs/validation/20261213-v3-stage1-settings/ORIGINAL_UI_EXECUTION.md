# V3 UI execution handoff — source-supported commands and remaining routes

## Current V3 execution update

The preserved original helper defaults below are source references. The actual
current Mac2 producer selects /Applications/Xcode_27.2.app/Contents/Developer;
Xcode.app on that host names 27.0. The new current controller requires explicit
toolchain identity and checks the actual tool output, without rewriting the old
controller or receipts. The current source/SDK binding, UI-only producer,
before/after inventories and original fixture execution are implemented in
Tools/PinkhaV3UIAcceptance/README.md and its Python tools. Appc241f4f5 incorporates
the canonical static-persistence SDK448b6851. Its BFT04 failed at the linkage
graph; no product acceptance is inferred. A subsequent canonical contract can
be integrated normally before selecting that App/UI pair. Runtime27.0 remains
separate from the current Xcode/SDK27.2 compiler.


Observed source: 3c232feb1853b3dbe1ee8e47b6eaaf9dacae3915.
Prepared by Ayala on 2026-12-13 for Shira's original Apple lane.
No Apple command, simulator preparation, UI test, compiler, or release operation was run by this handoff.

## App build-for-testing

The command below is transcribed from Tools/PinkhaDualEngineRuntime/build_main_immutable.py,
lines 9–11 and 99–100. It must be run by the admitted current Apple owner, with the
current owned source, retained private SourcePackages, measured resources, and
fresh evidence paths. Do not execute that historical script wholesale: its main14
root, dependency receipt hashes, resource allowance and exact old product inputs
belong to its original execution.

Pass a Python argument list so the inherited build-setting syntax is literal:

~~~python
flags = (
    "$(inherited) -D DEBUG -D PINKHA_DUAL_ENGINE_RUNTIME"
    " -D PINKHA_NATIVE_DERIVED -D PINKHA_NATIVE_T5_LOOKUP_V1"
    " -D PINKHA_NATIVE_T2_AUTHORIZED_READ_V1"
    " -D PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1"
)
environment = dict(
    os.environ,
    DEVELOPER_DIR=str(verified_developer_directory),
    PINKHA_ANY_NATIVE_ARTIFACT="verified-unified-v1",
    PINKHA_NATIVE_T2_AUTHORIZED_READ_V1="1",
)
environment["PATH"] = (
    "/opt/homebrew/bin:/usr/local/bin:" +
    environment.get("PATH", "/usr/bin:/bin")
)
settings = [
    "OTHER_SWIFT_FLAGS=" + flags,
    "ENABLE_TESTABILITY=YES", "ONLY_ACTIVE_ARCH=YES", "ARCHS=arm64",
    "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-",
    "CODE_SIGNING_ALLOWED=YES", "CODE_SIGNING_REQUIRED=YES",
    "PROVISIONING_PROFILE_SPECIFIER=",
]
app_argv = [
    "xcodebuild", "build-for-testing",
    "-project", str(source / "Anytype.xcodeproj"),
    "-scheme", "Anytype", "-configuration", "Debug-Anytype",
    "-destination", "generic/platform=iOS Simulator",
    "-derivedDataPath", str(app_derived),
    "-clonedSourcePackagesDirPath", str(app_derived / "SourcePackages"),
    "-resultBundlePath", str(evidence / "App.xcresult"),
    "-onlyUsePackageVersionsFromResolvedFile",
    "-disableAutomaticPackageResolution",
    "-jobs", str(current_admitted_jobs),
    *settings,
]
~~~

The historical command used four jobs. That is not a new resource admission.
The built app is app_derived/Build/Products/Debug-Anytype-iphonesimulator/Anytype.app.
The generic destination is a build destination; test execution uses the actual owned
simulator UDID and an existing current controller profile that admits that runtime.
Neither the source SHA nor a label alone proves the middleware/SDK/runtime bytes.

## Original Stage1 UI runner

The original helper is ui_only_project(app) in
Tools/PinkhaNativeDerived/rerun_original_ui.py. It validates the original project
shape, copies PinkhaStage1Acceptance.xcodeproj to PinkhaPrebuiltUI.xcodeproj, and
removes the generated copy's implicit application dependency only. It preserves
all original test sources.

The original main build controller copies every tracked PinkhaStage1Acceptance file
into a new private ui_source directory, verifies each byte hash, and calls only this
original function (AST extraction avoids importing historical controller globals).
Do not generate into the frozen App checkout. Separate App and UI DerivedData are
necessary because Xcode can prune products in a reused build destination.

~~~python
ui_argv = [
    "xcodebuild", "build-for-testing", "-project", str(generated_ui_project),
    "-scheme", "PinkhaPrebuiltUI", "-configuration", "Debug-Anytype",
    "-destination", "generic/platform=iOS Simulator",
    "-derivedDataPath", str(ui_derived),
    "-resultBundlePath", str(evidence / "UI.xcresult"),
    "-jobs", str(current_admitted_jobs),
    *settings,
]
~~~

UI target: PinkhaStage1AcceptanceUITests.
Runner: ui_derived/Build/Products/Debug-Anytype-iphonesimulator/PinkhaStage1AcceptanceUITests-Runner.app.
Original install_ui_runner(..., configuration="Debug-Anytype") validates its real
bundle ID com.gloiiire.PinkhaStage1AcceptanceUITests.xctrunner, installs it into the
owned simulator and reads the registered container back.

NativeApp/UITests/NativeLaunchTests.swift is a different runner, referenced by
NativeApp/AnyNative.xcodeproj. The helper repair in 97686f70 is not compiled by the
Stage1 project. The existing prebuilt native runner controllers are
Tools/PinkhaDualEngineRuntime/build_prebuilt_native_ui.py and
build_prebuilt_native_ui8ac.py; their product/source qualification must remain intact.

## Choose the original preparation for the requested UI lane

Each lane starts with its own fresh disposable simulator/account. Fixture files are
read from the actual io.anytype.app data container's Library/Application Support.
Never author IDs or substitute one fixture schema for another.

| UI scope | Original native selector | Environment / emitted fixture |
| --- | --- | --- |
| Stage1 editor and combined engine retention | AnytypeTests/PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState() | The original editor preparation environment is empty. It creates a local-only account named Pinkha Stage 1 Acceptance, real Space, Pinkha/Note/Page and native input probe. Emits pinkha-stage1-acceptance-state.json. |
| Inspector / Inspector search / quote drop | AnytypeTests/SimulatorAcceptancePreparationTests/prepareRealUIFixture() | PINKHA_SIMULATOR_ACCEPTANCE_PREPARATION=1; PINKHA_SIMULATOR_UI_DISPOSABLE=1. Emits pinkha-simulator-ui27-fixture.json. |
| Hanlin native read/create/consent/revocation | AnytypeTests/HanlinNativeAcceptancePreparationTests/prepareRealHostFixture() | Above two flags plus PINKHA_HANLIN_NATIVE_PREPARATION=1 and real source/run/runAttempt identity. Emits pinkha-hanlin-native-fixture.json. |
| Hanlin selected-block read/Return | AnytypeTests/HanlinSelectionAcceptancePreparationTests/prepareSelectedBlockFixture() | Above Hanlin native flags plus PINKHA_PREPARE_HANLIN_SELECTION_UI=1 and matching native/selection source/run/runAttempt identity. Emits pinkha-hanlin-selection-fixture.json. |

The source of these exact mappings is Tools/PinkhaSimulatorGate/run_wave15_acceptance.py,
LANES and preparation_environment. Hanlin preparation also requires a fresh account,
original Debug app group and disabled middleware logging before wallet creation.
The test creates native state through the original services; a success-only JSON
file is not a replacement.

For editor UI, use original fixture_environment("editor", actual_fixture,
app_language, actual_observed_device_language). It requires the opposite actual
device language and returns:

- PINKHA_ACCEPTANCE_SPACE_ID from spaceId.
- PINKHA_ACCEPTANCE_PINKHA_ID from pinkhaObjectId.
- PINKHA_ACCEPTANCE_NOTE_ID from noteObjectId.
- PINKHA_ACCEPTANCE_PAGE_ID from pageObjectId.
- PINKHA_ACCEPTANCE_DIRECTION: rtl for Hebrew or ltr for English.
- PINKHA_ACCEPTANCE_DEVICE_LANGUAGE from the actual opposite-language observation.

Also retain the original PINKHA_UI27_APP_LANGUAGE and
PINKHA_UI27_SELECTION_SCOPE=WAVE15_ACCEPTANCE context. Stage1's own launch helper
sets PINKHA_STAGE1_ACCEPTANCE=1 and PINKHA_UI27_ROUTE_OBSERVATION=1. The runner does
not write a saved engine preference.

## Actual xctestrun and local startup binding

Tools/PinkhaSimulatorGate/run_ui27.py contains the reusable original
test_configuration, inject and run_selection functions. They locate exactly one
actual target in the built .xctestrun, add target EnvironmentVariables, point the
UI target at the exact built App and select only the requested original methods.
The native selector must match the compiler's actual enumerated Swift Testing
identity; the original run_selection handles suite selection and independently
requires the expected named result. The combined consumer stage also retains exact
invocation/enumeration/zero-skip results.

Command shape:

~~~python
[
    "xcodebuild", "test-without-building",
    "-xctestrun", str(actual_scoped_xctestrun),
    "-destination", "platform=iOS Simulator,id=" + actual_owned_udid,
    "-parallel-testing-enabled", "NO",
    "-test-timeouts-enabled", "YES",
    "-default-test-execution-time-allowance", "300",
    "-maximum-test-execution-time-allowance", "300",
    # -only-testing values come from the original controller's actual enumeration.
    "-only-testing:" + exact_original_target_and_selector,
    "-resultBundlePath", str(fresh_xcresult),
]
~~~

Do not invoke run_ui27.execute with fabricated GITHUB_RUN_ID, GITHUB_RUN_ATTEMPT,
GITHUB_SHA or an obsolete runtime profile. That top-level historical entry requires
its real CI context and legacy runtime admission.

A supported original *local* identity already exists:
Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_host_acceptance_current.py
creates runID from time.time_ns() // 1000, runAttempt "1" and a fresh nonce, explicitly
labels it "unique local receipt identity, not a GitHub Actions run ID", and binds the
admitted sourceCommit. This does not grant admission to arbitrary current products.

For editor/Torah startup, the current original additive hooks are:

- wave2/materialize_torah_control.py: composes the exact reviewed original host
  without changing stage, result, owned-simulator cleanup or product-admission gates.
- wave2/torah_ui_consumer.py: before_ui, prepare_ui, after_ui.
- wave2/torah_ui_profile.py: startup_environment and validate_startup_environment.

The original materializer CLI is:

~~~text
python3 materialize_torah_control.py \
  --original-host <exact reviewed original F host> \
  --output <fresh private materialization directory>
~~~

It requires original host SHA256 e8776c517b57fffbe5e941be0df64eade3b4fcc6c5411aceffa56adaec0c681b.
Its output alone is not the full controller closure or product admission. The
selected current qualified controller must carry the actual SDK/runtime/source,
installed code, simulator and producer receipts; do not rewrite the old constants
or expected hashes to make a different candidate pass.

prepare_ui consumes the *actual retained* admission.json, successful preparation
result.json, invocation.json, owned-simulator.json and exact native fixture bytes,
then produces PINKHA_UI27_STARTUP_BINDING_JSON and matching environment fields.
The existing PinkhaDisposableStartupWarning checks that binding even before
dismissing any actual startup warning. It permits only the exact disposable
two-button loaded-account warning. The separate NativeApp helper permits only its
original one-button empty-account disclosure; do not interchange those guards.

The older build14 shared controller explicitly admits one iOS27.0 runtime/build.
Shira's actual iOS27.2 simulator must use an existing appropriately qualified
current profile, not a relabelled old runtime or forged device receipt.

## Exact UI classes and present coverage

- PinkhaStage1AcceptanceUITests: three original editor journeys plus
  testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen in the local combined
  editor lane. The latter still expects the pre-PR5 root engine selector at 3c232.
- AnytypeComprehensiveAcceptanceUITests: original Inspector/property/source methods.
- HanlinNativeAcceptanceUITests/testRealNativeConsentCreatePageAndAuthorityRevocation.
- HanlinSelectionAcceptanceUITests/testRealSelectedBlockReadAndReturn.
- HanlinSaveMessageAcceptanceUITests: original save and stop-after-durable-root
  methods, requiring a retained admitted foreground process and mounted preparation.
- HanlinSaveMessageSetupUITests: existing original-UI setup helpers only, not save
  acceptance. They cannot be substituted for the actual acceptance methods.

None of the existing exact Hanlin native/selection selectors directly proves the
new external bridge's active-only top strip or original AI Settings row. Native
consent/read/return PASS must not be relabelled strip/settings visual acceptance.

The 3c232 Stage1 engine test's same mounted document/block and cold reopen checks
must remain. Returning to SpaceHub with Back before switching would replace the
mounted-editor requirement. Source confirms an existing alternative:
SpaceHubCoordinatorView presents profileData as a settingsHost(.profile) sheet,
ProfileView's owner edit action presents SettingsCoordinatorView, and a settings
request dismisses the parent profile before performing the engine transition.
The exact original UI path to that owner profile is being qualified separately.

UI route repairs are being made only in a new child branch. The frozen 3c232 App
candidate is unchanged. No test, fixture, historical receipt or qualifier has been
reported as passing solely from this source handoff.
