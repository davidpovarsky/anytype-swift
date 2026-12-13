# Current V3 UI acceptance

This is a new current producer/consumer. It reuses the original Stage1 preparation,
test methods, startup binding, descriptor transformation, enumeration and result
validators. It does not edit a historical controller, pin, fixture or receipt.

The current App candidate supplied by Shira is
c241f4f5cbe6ceb000fc27efbca46218b99b78bd, including canonical Hanlin source
448b6851d7b83d477d22b842830e3e4f8061d28c. The UI-only commit must be a descendant
with no App, fixture, dependency, native-engine or SDK-contract delta. The intake
checks that condition; it is not a configurable exception list for product changes.

## Actual toolchain and runtime

Run the current controller with Python3.11 or newer. It verifies the live
`hashlib.file_digest` capability required by the unchanged Hanlin installer
before creating its evidence root. The shared `check_original_sdk(commands,
source)` helper uses `sys.executable -B` and records that actual controller
interpreter's executable/resolved path, full version, implementation, PID and
successful capability probe beside the original check command's receipt. It
retains the installer's `--mode application-v1 --check` arguments and its120s
budget. No original installer source, dependency receipt or SDK pin changes.

This repairs an observed Mac2 failure: `/usr/bin/python3` is3.9 and the original
check failed in `native_artifacts.py` because `hashlib.file_digest` was absent.
The available Python3.12.16 interpreter is explicit at invocation time:
`/opt/homebrew/opt/python@3.12/libexec/bin/python3`. The controller does not
silently select a different binary from PATH or treat an interpreter check as
SDK/build/UI acceptance. Older UI build receipts remain unchanged; a successor
controller requires its own actual source pairing and runner build receipt.

The App producer uses
/Applications/Xcode_27.2.app/Contents/Developer. Xcode.app on this host names an
older toolchain, so the current producer and consumer require an explicit
developerDirectory and xcodeVersion. They run xcodebuild -version and
xcrun --find xcodebuild under that recorded environment and compare the actual
version and binary location. Both build-environment receipts must match that
same directory. Historical API source is retained byte-for-byte; only the new
current Commands subclass supplies the selected environment.

The original consumer's device/result validator remains iOS 27.0 / build 24A434,
arm64, iOS Simulator. The installed runtime and device type are observed before
any simulator is created. Xcode/SDK 27.2 and simulator runtime 27.0 are separate
identities. No installed simulator UUID or GitHub run ID is invented.

## 1. Produce the UI runner separately

Read the actual fresh resource observations and choose the explicit limits and
job count in the existing parent resource allocation. The five required integer
limits are maximumElapsedSeconds, minimumFreeDiskBytes, maximumNewDiskBytes,
minimumHostFreeRAMBytes and maximumOwnedProcessRSSBytes. The original minimum
2 GiB disk floor cannot be reduced. RAM observation is the vm_stat sum of free,
inactive and speculative pages multiplied by the actual page size; owned RSS is
the sum for only this controller's process groups. The owner must include peer
reservations and operating-system margin when choosing these limits.

Copy the Python tools from the exact UI commit into an owned directory. Keep the
App checkout at its compiled commit. Source and UI commits are explicit:

    python3 -B /OWNED/Tools/PinkhaV3UIAcceptance/produce_ui.py \
      --source-root /Users/m1/builds/pinkha-shira-v3-49d39a71/source \
      --app-source APP_COMMIT --ui-source UI_COMMIT \
      --root /OWNED/NEW_UI_PRODUCER_ROOT \
      --resource-limits /OWNED/LIVE_UI_BUILD_LIMITS.json --jobs ADMITTED_JOBS \
      --developer-dir /Applications/Xcode_27.2.app/Contents/Developer \
      --xcode-version 27.2

The uppercase command operands are required actual inputs, not example receipts.
Do not run this command through a shell variable expansion that interprets the
literal inherited Swift flag. The tool builds an argv list directly.

The producer reads all 15 tracked PinkhaStage1Acceptance files from Git, reads
back the bytes, and calls the unchanged
Tools/PinkhaNativeDerived/rerun_original_ui.py:ui_only_project. Its UI DerivedData
is separate from App DerivedData. It never builds Anytype, installs an app, or
creates a simulator. It records the current producer source, toolchain,
environment, original command start/result, before/after source copies, log,
Products inventory, descriptors and two actual owned-group observations.
PASS_UI_BUILD_ONLY is not UI acceptance.

For an existing parent UI-build supervisor, prepare_ui.py provides the same
preparation and after-capture operations without running xcodebuild. Pass
--capture on the second invocation and a new --receipt path. It never changes
App HEAD. The consumer regenerates the project independently and compares the
copy and generated project to the original generator output.

## 2. Preserve actual App producer inputs

Every file below is passed as an explicit pin:

    {"path": "/absolute/unaliased/file", "bytes": ACTUAL_BYTE_COUNT,
     "sha256": "ACTUAL_SHA256"}

The consumer does not impose a basename on these App inputs.

App process.json contains the original pid/pgid, source, command and started,
plus producerCodeSHA256 and environmentSHA256. Preserve exact producer.py and
the following environment object before Popen:

    {
      "schema": "pinkha-v3-build-environment-v1",
      "source": "ACTUAL_APP_SOURCE_SHA",
      "capturedAt": ACTUAL_TIME_BEFORE_POPEN,
      "capturePhase": "BEFORE_POPEN",
      "values": {
        "DEVELOPER_DIR": "/Applications/Xcode_27.2.app/Contents/Developer",
        "PINKHA_ANY_NATIVE_ARTIFACT": "verified-unified-v1",
        "PINKHA_NATIVE_T2_AUTHORIZED_READ_V1": "1"
      }
    }

The original producer terminal receipt must contain exit=0, stopReason=null,
headUnchanged=true, trackedClean=true, groupObservations=[[],[]],
nonempty actual xctestrun paths, and appExists=true. A successful original BFT
terminal marker is also required. BFT01–03 exit65, empty descriptors and
appExists=false are failures; a new wrapper does not change their result.

App sourceBefore/sourceAfter use Shira's actual
pinkha-v3-tracked-source-inventory-v1 schema:
source, created, count, bytes and entries[{path,mode,blob,sha256,size}].
Gitlinks retain kind:gitlink. Capture times may differ; entries must be exactly
equal. Every managed Git input is required, including noncompiler files.
The consumer rechecks mode, Git blob, SHA256 and physical content against the
compiled commit. Ignored dependencies are not silently included or excluded
through this source proof.

RESULT also binds sourceInventoryBeforeSHA, sourceInventoryAfterSHA,
sourceInventoryMatched=true and sourceInventoryFiles. Product inventory is the
unchanged original shared inventory(Products) output. Preserve the original
xctestrun and choose its actual Products-root relative filename/hash.

## 3. SDK and Heart provenance

After the physical check, `bind_dependency_producer(proof, producer_result)`
also joins both dependency proofs to the pinned result of the same App BFT.
It requires the original `sdkInventoryMatched` and `heartInventoryMatched`
booleans to be true, no dependency-capture error, all four original
`sdk/heart-inventory-before/after.jsonSHA256` result fields to match the supplied
file pins, and `sdkMarkerSHA256` to match the current original SDK receipt.
The field labels are the existing producer contract; supplied file paths remain
explicit and need not use those basenames. A failed producer capture cannot be
replaced by a later matching inventory. This join occurs before Product cloning.

Before and after BFT, capture SDK inputs with the original
Tools/Hanlin/application_source.py:installed_inventory function. This preserves
the original tracked-input rule and only its existing metadata exclusions.
The consumer requires before == after == actual physical inventory ==
the current application marker's inventory. It checks schema
pinkha-hanlin-original-application-source-v2, current contract SHA/revision and
the marker bytes, then runs the unchanged original command:

    python3 Tools/Hanlin/prepare_sdk.py --mode application-v1 --check

This is the full application profile, not packages-v1.

The Heart input map is {pathRelativeToLibXCFramework:{bytes,sha256}}. Its before
and after values must match every physical file and the original
native-heart-copy.json files list (paths relative to App source). That receipt's
original at/source/donor fields are retained, never rewritten. Shira's current
original copy has 19 files; the code verifies the complete actual inventory,
rather than accepting a count as proof.

capture_dependencies.py writes new observations through those exact APIs:

    python3 -B /OWNED/Tools/PinkhaV3UIAcceptance/capture_dependencies.py \
      --source-root ACTUAL_APP_CHECKOUT --source-commit APP_COMMIT \
      --heart-receipt ORIGINAL_NATIVE_HEART_COPY_RECEIPT \
      --root NEW_BEFORE_OR_AFTER_OBSERVATION_DIRECTORY

This only captures physical input evidence. It does not accept SDK/native tests
and must not be relabeled as an earlier pre-build observation if run later.

## 4. Current admission

The consumer admission has these top-level fields:

- schema: pinkha-combined-host-acceptance-admission-v1
- executionEnvironment: SentinelX-owned-Mac
- producerKind: PINKHA_SHIRA_V3
- buildConfiguration: Debug-Anytype
- sourceRoot, sourceCommit, uiSourceCommit
- toolchain: {developerDirectory: actual absolute path, xcodeVersion: "27.2"}
- appLanguage: en or he; appearance: light or dark; deviceFamily: iphone or ipad
- deviceType: an identifier returned by the actual simctl inventory
- methods: a nonempty distinct subset of the original editor methods below
- resourceLimits: the five actual current limits described above
- builds: {app: BUILD_ROW, ui: BUILD_ROW}
- dependencies: {sdk: INPUT_ROW, heart: INPUT_ROW}

Each BUILD_ROW contains file pins named process, result, log, sourceBefore,
sourceAfter, productInventory, producerCode and environment, plus
descriptorRelativePath and descriptorSHA256. The UI source before/after receipts
use pinkha-v3-ui-source-copy-v1 generated by produce_ui.py or prepare_ui.py.
Each INPUT_ROW contains file pins before, after and receipt.

The four supported original methods are:

- testAppWideDirectionPersistenceAndInteractiveBack
- testMultiBlockEnterCreationAndTypingLifecycle
- testDocumentSourcesEntryOpensExistingSearch
- testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen

First use --admission-only:

    python3 -B /OWNED/Tools/PinkhaV3UIAcceptance/current_ui.py \
      --admission ACTUAL_ADMISSION_JSON --admission-sha256 ACTUAL_ADMISSION_SHA256 \
      --root FRESH_ADMISSION_ROOT --admission-only

It validates current source, dependency receipts, compiler, signed Products,
original descriptor inverse and installed runtime. It does not create, install
or launch a simulator. Its status explicitly says NOT_ACCEPTANCE.

Then run the same command with a different fresh root and without
--admission-only. It creates one owned fresh original-style editor simulator,
sets the original opposite device language, installs actual signed App/runner,
and invokes only the unchanged
AnytypeTests/PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState().
That creates the real disposable account/Space/objects and original fixture.

The unchanged startup_environment API binds the actual fixture bytes, actual
preparation command/result, source/admission, installed code carriers and newly
observed simulator. The local run identity is explicitly a unique local receipt
identity, not a GitHub Actions identity. It invokes the actual selected original
UI methods, requiring exact enumeration/counts/methods/device/runtime with zero
skips. It preserves original private witnesses and only shuts down its own new
simulator. It checks owned groups and cloned Products again on return.

The result claims only the named methods/configuration that actually passed.
It never claims release, TestFlight, full device/language matrix, physical-device
acceptance, Hanlin strip behavior, or other UI suites from this editor selection.

## Mounted Settings route

Only testUnifiedEngineSwitchRetainsHeartDocumentAndColdReopen and its new
test-only navigation helper change. The original preparation, all other test
methods, typed markers, exact block/editor identity assertions, cold reopen and
entire PinkhaDisposableStartupWarning suffix remain unchanged.

The source-supported original route is:

1. Document More → Properties → the existing readonly owner participant value.
2. PropertyValueCoordinator → readonly ObjectPropertyListView native List row.
3. ObjectPropertyOption.screenData → participant alert/spaceMember.
4. PropertiesListCoordinator → ObjectSettingsCoordinator → EditorRouter →
   EditorPageCoordinator → pageNavigation.open.
5. SpaceHub's alert path dismisses presentations and sets profileData without
   pushing or popping HomePath. Its existing settingsHost wraps ProfileView.
6. ProfileView's owner x32/Edit button presents the original SettingsCoordinator.
7. Any returns through the original pinkha.native.settings button and selector.

The fixture account name is the existing preparation's "Pinkha Stage 1 Acceptance".
The helper waits for the native List cell before the participant tap and for the
original owner profile edit action. It never injects engine preferences, navigates
Back to SpaceHub, creates an extra account, or recreates the document.

The source proves the route, while actual AX labels/hit points and Swift/UI
compilation still require the real current Apple run. A missing/hit-test-failing
original action is a test failure with retained evidence, not a fallback to a
different document or fabricated test-only route.

## Portable verification

test_current_ui.py validates current input rejection, exact original adapter
loading, real temporary Git source identity, SDK/Heart physical drift, original
UI project generation, selection/enumeration guards and unchanged byte pins.
Its temporary in-memory build/SDK/native values are explicitly unit controls;
they are never product, fixture, native or UI receipts.

    python3 -B Tools/PinkhaV3UIAcceptance/test_current_ui.py

Apple compile, signed App, original fixture execution and actual UI results are
separate evidence. None was performed by Ayala on the GCP source worktree.

## Actual Xcode 27.2 runner repair, 2026-12-13

The first real UI-only build (`faf27d94` paired with App `e4554f35`) failed with
Swift region-isolation diagnostics in the existing
`HanlinSaveMessageSetupUITests.setUpWithError`. Its two pure helpers `require` and
`setupError` read no actor-owned state; both now explicitly declare `nonisolated`.
All setup statements, test bodies, assertions, deadlines and fixtures remain
byte-identical. Current pairing accepts only those two exact annotations in that
additional file and rejects any other edit there. This does not disable Swift
concurrency checking or change compiler flags.

The same attempt observed four new empty directories beneath the generated
project: `project.xcworkspace/xcshareddata/swiftpm/configuration` and its parents.
Current UI preparation creates those empty directories with mode `0700` before
the initial snapshot. Original project and scheme file bytes stay unchanged.
The full generated-project inventory, including every directory and any file,
is still compared exactly before/after, against physical files and against an
independent original-generator replay. No added file or symlink is ignored.
The failed attempt remains retained; a later native build is separate evidence.

The second real attempt (`219e770d`) passed the full before/after input match
and the pure-helper compilation, then exposed the next SDK 27.2 diagnostic:
`NSStringFromCGRect` was replaced by `NSCoder.string(for:)`. The existing
`dismissChangedQueryPicker` helper now uses exactly that compiler-prescribed
formatter. The `Set` of frames, uniqueness requirement, geometry checks, original
dismissal gesture and cancellation deadline remain unchanged. Pairing admits only
that one expression rename in `AnytypeComprehensiveAcceptanceUITests.swift`; a
modified uniqueness or cancellation gate is rejected by focused controls.

The third native attempt (`f856ab57`) compiled both prior repairs and preserved
all input inventories, then diagnosed an actor hop in Authoring's synchronous
`tearDownWithError`: its `attachEvidence` method observes the UI on MainActor.
Only that lifecycle declaration becomes `@MainActor tearDown() async throws`;
the original evidence call and every test body are byte-identical. XCTest awaits
its asynchronous teardown after each method. No detached task, skipped evidence,
`assumeIsolated`, `unchecked Sendable`, or relaxed concurrency mode is introduced.
Pairing checks the complete file against this one exact hook change. This uses
Apple's documented [MainActor asynchronous XCTest teardown](https://developer.apple.com/documentation/xctest/set-up-and-tear-down-state-in-your-tests).

## Original managed App producer

The current V3 adapter accepts an additional explicit App producer route. `process.command` and `process.pid`/`pgid` remain the original `mac-storage build` wrapper. The `actualXcodebuild` pin points to the independently captured `pinkha-v3-managed-xcodebuild-identity-v1` receipt: actual executable/argv from Darwin `KERN_PROCARGS2`, child PID/parent/group and process-birth text, capture time, original wrapper command, original wrapper source snapshot, and the byte-exact running lease snapshot. It is not a derived or substituted producer command.

The admitted original mac-storage source is 33,379 bytes with SHA-256 `612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9`, observed on Mac2 for BFT07. Both that physical source and its pre-launch snapshot must match. The lease must bind the wrapper and actual child, workspace/project/profile, cache keys and paths, resource estimate and live capture interval. The observed child argv must equal the exact original wrapper expansion, including the wrapper-owned DerivedData and package-cache paths. All original App scheme, Debug, compile-condition, signing, source, dependency and artifact checks still apply. The child Developer directory must also equal the separately recorded environment and observed current toolchain. Child compiler closure and wrapper closure are both required.

The original three `values` in the build-environment schema remain exact. An explicitly supplied `ancillaryValues` object may contain only `PATH` and `PYTHONDONTWRITEBYTECODE=1`; it does not replace those three values. The process capture's wall-clock timestamps and the timezone-bearing lease timestamp are compared directly. The original local `lstart` process-birth text is preserved as an observation; the adapter does not invent a timezone for it.

Direct UI producer admission remains separate. A direct producer cannot borrow a managed child receipt, and this managed route cannot impersonate a UI build. Failed BFT01–06 remain failed; missing historical child captures are not reconstructed. BFT07 source and receipt verification here does not claim that its compilation, App tests or UI journeys have passed. A final successful producer, physical Products, original inputs, signatures and real XCTest results remain mandatory.

Eight added portable controls exercise wrapper/child separation, capture timing and closure, lease mutation, unchanged compile flags, source/lease tampering, cache/resource injection, direct-UI separation, and the observed child/environment toolchain binding. They use labeled synthetic temporary controls only, never native product receipts. The 19 existing test method bodies, original fixtures and UI sources remain unchanged.
