# Existing producer caller: current original Properties products

This is an integration recipe for the existing root-owned producer. It is **not an executed producer receipt**. There were no successful current App/native/UI products when this source was published. Keep all actual old failures and original owner receipts.

## 1. Freeze the real source and original generated UI project

Use the reviewed current shared source, actual selected Xcode 27.2, original fixed SDK handoff and actual package cache. Do not edit pins, generated source, assertions or capability flags to satisfy this collector.

The original UI generator is `Tools/PinkhaNativeDerived/rerun_original_ui.py::ui_only_project`. Run that existing generator once under the producer's ownership if its generated project is absent. It refuses overwrite. The generated original project must be present before `capture-inputs` so that its complete project/scheme/source membership is recorded before both builds:

```python
sys.path.insert(0, str(APP / "Tools/PinkhaNativeDerived"))
from rerun_original_ui import ui_only_project
UI_PROJECT = ui_only_project(APP)
```

`APP`, `PRODUCER_EVIDENCE`, `NATIVE_DERIVED`, `SOURCE_PACKAGES`, `KIT_CHECKOUT` and the actual retained native receipt are real existing/owned paths supplied by the producer, never invented receipt fields. `KIT_CHECKOUT` must be the actual `torahinspectorkit` checkout used by the native build's `-clonedSourcePackagesDirPath` (or its actual default SourcePackages directory).

Both builds use the root's actual reviewed assignments:

```python
SETTINGS = [
    "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES", "ENABLE_TESTABILITY=YES",
    "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGNING_ALLOWED=YES",
    "CODE_SIGNING_REQUIRED=YES", "CODE_SIGN_IDENTITY=-",
    "PROVISIONING_PROFILE_SPECIFIER=",
    "SWIFT_ACTIVE_COMPILATION_CONDITIONS=$(inherited) "
    "PINKHA_DUAL_ENGINE_RUNTIME PINKHA_NATIVE_DERIVED PINKHA_NATIVE_T5_LOOKUP_V1 "
    "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1",
]
```

Retain the actual effective inherited `RELEASE_ANYTYPE` in the App compiler witness. Do not replace this assignment with an `OTHER_SWIFT_FLAGS` override. Do not add `DEBUG`, fixture/managed qualification flags, alternate compiler channels or xcconfig overrides. Set the real `DEVELOPER_DIR` and `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-complete-rich-v1` in the actual producer environment. The original profile's unqualified/runtime-open states stay unchanged.

## 2. Observe the unchanged original SDK check

The original root interpreter is `/opt/homebrew/bin/python3.12`. The original helper's default application contract resolves to `APP/Tools/Hanlin/application-source.json`. An explicit identical contract is also accepted. The existing helper ignores optional `--source` and `--application-cache` in check mode; if the producer already supplies these, retain their actual absolute values. No other option or alternate contract is accepted.

Add observation calls around the **existing original** command. The observation helpers do not execute it:

```python
sys.path.insert(0, str(APP / "Tools/PinkhaSimulatorGate"))
import current_properties_products as products

sdk_before = products.start_sdk_check(APP, PRODUCER_EVIDENCE / "sdk-before.json")
sdk_argv = ["/opt/homebrew/bin/python3.12", str(APP / "Tools/Hanlin/prepare_sdk.py"),
            "--mode", "application-v1", "--check"]
sdk_log = PRODUCER_EVIDENCE / "sdk-check.log"
with sdk_log.open("xb") as stream:
    sdk_result = subprocess.run(sdk_argv, cwd=APP, stdout=stream, stderr=subprocess.STDOUT)
sdk_receipt = PRODUCER_EVIDENCE / "sdk-check-command.json"
products.record_sdk_check(APP, sdk_before, sdk_result, sdk_log, sdk_receipt)
if sdk_result.returncode != 0:
    raise SystemExit(sdk_result.returncode)
```

This must observe a real successful check of the fixed current installation. Do not relabel the old installer receipt or manufacture the check result. Before/after physical inventory equality is required; missing/changed source or native installation records stop intake.

## 3. Capture original inputs, then run the two existing builds

Call the capture API from the real producer script (or the corresponding capture-only CLI). Retain that actual script's bytes; the same immutable script can own both commands or be reused by separate jobs.

```python
from argparse import Namespace
inputs = products.capture_inputs(Namespace(
    app=APP, derived=NATIVE_DERIVED, kit=KIT_CHECKOUT,
    native_receipt=ORIGINAL_NATIVE_PRODUCER_RECEIPT,
    sdk_check=sdk_receipt, producer_script=Path(__file__),
    host_id=ACTUAL_SENTINEL_HOST_ID,
    output=PRODUCER_EVIDENCE / "inputs",
))
```

Equivalent capture-only CLI:

```text
python3 Tools/PinkhaSimulatorGate/current_properties_products.py capture-inputs
  --app <actual APP> --derived <actual native derived> --kit <actual Kit checkout>
  --native-receipt <retained original native producer receipt>
  --sdk-check <actual sdk-check-command.json> --producer-script <actual producer script>
  --host-id <actual Sentinel host ID> --output <new owned input-capture directory>
```

The actual original native command must build both whole native suites:

```text
xcodebuild build-for-testing
  -project Anytype.xcodeproj -scheme Anytype
  -configuration Release-Anytype
  -destination generic/platform=iOS Simulator
  -parallel-testing-enabled NO
  -skipPackageUpdates -disableAutomaticPackageResolution -onlyUsePackageVersionsFromResolvedFile
  -jobs 2 -hideShellScriptEnvironment
  -clonedSourcePackagesDirPath <actual package cache>
  -derivedDataPath <native derived>
  -resultBundlePath <new owned native build result>
  -only-testing:AnytypeTests/TorahNativeDerivedProductIntegrationTests
  -only-testing:AnytypeTests/TorahStage2TypePreservationTests
  <the actual SETTINGS above>
```

The second original command builds the UI runner, using `<native derived>-ui`:

```text
xcodebuild build-for-testing
  -project <APP>/PinkhaStage1Acceptance/PinkhaPrebuiltUI.xcodeproj -scheme PinkhaPrebuiltUI
  -configuration Release-Anytype
  -destination generic/platform=iOS Simulator
  -parallel-testing-enabled NO
  -skipPackageUpdates -disableAutomaticPackageResolution -onlyUsePackageVersionsFromResolvedFile
  -jobs 2 -hideShellScriptEnvironment
  -derivedDataPath <native derived>-ui
  -resultBundlePath <new owned UI build result>
  -only-testing:PinkhaStage1AcceptanceUITests/PinkhaNativeDerivedAcceptanceUITests/testRemainingNativeSourceFilterEditing
  -only-testing:PinkhaStage1AcceptanceUITests/PinkhaNativeDerivedAcceptanceUITests/testRemainingUniversalTypePickersAndMixedSet
  <the same actual SETTINGS above>
```

These are original build shapes, not executed results. The producer retains its existing command supervision and resource ownership. Around each actual command, record its result and collect its original artifacts before clearing intermediates:

```python
# Repeat for the actual native and UI argv owned by this existing producer.
started_at = products.now()
log = PRODUCER_EVIDENCE / (role + "-build.log")
with log.open("xb") as stream:
    result = subprocess.run(actual_argv, cwd=APP, stdout=stream, stderr=subprocess.STDOUT)
command_receipt = PRODUCER_EVIDENCE / (role + "-command.json")
products.record_build_command(APP, role, started_at, result, log, Path(__file__), command_receipt)
if result.returncode != 0:
    raise SystemExit(result.returncode)
products.capture_build(Namespace(
    inputs=Path(inputs["path"]), role=role, command=command_receipt,
    output=PRODUCER_EVIDENCE / (role + "-capture"),
))
```

`capture_build` emits one `PINKHA_CURRENT_PROPERTIES_BUILD_V1` digest marker per role. Keep command logs in their actual files; do not flood/truncate the Sentinel terminal. Captured Swift source lists must include the full original target membership and actual compiler invocation. The collector never infers compilation from a timestamp/source-cache manifest. Generated Swift input bytes are retained alongside their real original paths.

## 4. Seal only after actual Sentinel termination

Obtain the actual terminal notification(s) through Sentinel, retain the exact response bytes and independently observed job IDs/hashes. One actual job may contain both role markers; otherwise use the two actual distinct jobs. No local value goes into a GitHub run field.

```text
python3 Tools/PinkhaSimulatorGate/current_properties_products.py seal
  --native-build <native-capture/build.json>
  --native-terminal <actual native job notification.json>
  --native-terminal-sha256 <observed SHA256> --native-job-id <observed actual job ID>
  --ui-build <ui-capture/build.json>
  --ui-terminal <actual UI job notification.json>
  --ui-terminal-sha256 <observed SHA256> --ui-job-id <observed actual job ID>
  --output <new current-products.json>
```

The sealed result says only `CURRENT_ORIGINAL_PRODUCTS_ONLY_TESTS_NOT_RUN`. It preserves source and producer origins; it does not mark a test passed. Seal and intake both revisit retained original compiler/log/source witnesses and all products.

## 5. Existing local admission, preflight and original Properties sequence

Create the actual local admission parent only after the products have closed successfully, using the existing `local_properties_origin.py --create-admission`. Retain its real Sentinel terminal; use the unchanged local preflight to allocate the exact new owned simulator. Source/tree/controller/toolchain/host must match the frozen compiled cohort.

Run the existing controller with its ordinary `properties-set` arguments and the additional typed intake:

```text
python3 Tools/PinkhaSimulatorGate/run_wave15_acceptance.py
  --app <same exact APP> --evidence <local admission evidence root>
  --derived <new independent private clone root>
  --lane properties-set --device ipad --language en
  --local-admission <actual completed admission-parent notification.json>
  --local-admission-sha256 <observed SHA256>
  --local-parent-job-id <observed parent job ID> --local-host-id <actual host ID>
  --current-properties-products <current-products.json>
  --current-properties-products-sha256 <observed seal SHA256>
  --current-native-job-id <observed native producer job ID>
  --current-ui-job-id <observed UI producer job ID>
```

Use a new independent private clone root outside the source/producer directories. The consumer creates its corresponding `-ui` root and byte-qualifies both complete APFS copies. It neither resolves nor rebuilds dependencies. It invokes the existing native preparation, original two UI methods and original preservation postflight; normal installation and code/store/binding equality are not weakened.

Keep the actual execution terminal separate. A controller result of `LANE_PASS_LOCAL_TERMINAL_PENDING` requires the existing `local_properties_origin.py --reconcile` with the real execution job/notification. Native/UI/test failure, missing original receipt, changed source, old runtime, incomplete products or absent compiler witness stays a failure. No broader UI or release acceptance follows automatically.
