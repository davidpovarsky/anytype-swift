# Original NativeApp UI on current Pinkha V3

This is a source and producer adapter for the existing NativeApp tests. The current
UI successor replaces one obsolete catalog preparation helper and adds one
Settings scope plus two separate real-stream activity scopes; all 28 original
method bodies and fixture declarations remain
byte-exact. It preserves the fixture protocol, App, SDK, historical receipts,
signature checks, timeouts and result parser. It builds the separate runner once and admits
only a successful actual App build plus a successful actual runner build.

## Source and coverage

The current paired App source is `c821f0c60a640cb2f6e8771919edcc700461caa9`.
The exact unchanged original NativeApp inputs were first bound at
`e4554f355bd062902f730e4f0b230305b7902f1d`; current Git bytes still match
all original source pins below. The runner copies the explicitly pinned successor
NativeLaunch file from the adapter commit, after proving that restoring one helper
and removing the added Settings block reconstructs the entire original file.
Removing the separate held-stream block first reconstructs the exact published
0eaf catalog file, proving that all 29 prior NativeLaunch methods are unchanged. The explicit general-guard BASE is
`c0480dad97545594ac4c92a7f2afd57c6e562b66`, preserving d2 and the combined App ancestry.
Stage1-specific startup, fixture and test selection are not reused as NativeApp acceptance.

| Original input | SHA256 | Scope |
| --- | --- | --- |
| NativeApp/UITests/NativeLaunchTests.swift | `0a1072e809afbd6ac560930447ff36fc040507f950cb55ba8d67ca4e9fedd4d2` | Frozen App baseline; all 28 method bodies and fixtures preserved in the reviewed UI successor |
| NativeApp/UITests/NativeHistoryTests.swift | `2772d790979de88a3b622f17453a91ca792114292016f01e31386de7f4f614ca` | One original saved-history journey copied byte for byte |
| Original native projection | `3c666726a42f9e42b481f82e45d90362079c0c0ff062192e4b5c3461ea1f02ec` | Original `project_bytes` and `scheme_bytes` |
| Original descriptor source | `44d78ead1e0fc37e444187360844a77c079e552f80fa1c47a9e8f14a259d7fde` | Original `bind`, without historical main/intake |
| Original enumeration source | `42d56e2193643fde5ae6f329b63a123fee89a2ef22d858e3bea8aeb94cd0d3d5` | Exact compiled method inventory |
| Original XCTest parser source | `af126a59d47fec07b0d465c0077c812fb5f52cfcadf71a2da22cebb969e21b91` | Actual xcresult cases; no stdout-derived PASS |

`METHOD_MAP.json` lists every method and the original additional requirements.
The compiled successor contains those 29 original methods (28 NativeLaunch and
one History), the prior added Settings method and two activity methods: 31
NativeLaunch plus one History. Compilation of these 32 methods is not runtime acceptance.
The runner target is `PinkhaAnyNativeUITests`; the generated project is
`AnyNativeTransitionUI.xcodeproj`; its scheme is `PinkhaAnyNativeTransitionUI`.
Its only build product is the UI runner, using the original Debug configuration.
The tested App is the separately built Debug-Anytype `io.anytype.app`.

Five separately admitted selectors are executable through this focused adapter:

| Stage | Exact selector | Original contract |
| --- | --- | --- |
| `hanlin-consent` | `PinkhaAnyNativeUITests/NativeLaunchTests/testCreateEditHanlinConsentBackgroundAndColdReopen` | Real account/document/edit; cancel/allow read consent; background and cold reopen; one native body retained |
| `hanlin-selected-context` | `PinkhaAnyNativeUITests/NativeLaunchTests/testHanlinSelectedContextAndSeparateCreateConsentSurviveColdReopen` | Original finite trusted loopback HTTPS fixture; selected Unicode content; denial/allow read; separate denial/allow create; exact fixture verification; cold reopen |
| `hanlin-original-settings` | `PinkhaAnyNativeUITests/NativeLaunchTests/testHanlinCatalogSettingsStayInsideOriginalAnySettings` | Additional scope: original Any root Settings, one Models/Providers row each, original loaded panels and dismissal, Any engine retained, no strip during idle states |
| `hanlin-local-activity-completion` | `PinkhaAnyNativeUITests/NativeLaunchTests/testHanlinActualHeldStreamStripThenCompletion` | Additional scope: actual original first SSE event held for at most 30 seconds, visible 3-pixel line above the original navigation, all six original rounds and native assertions, no strip after completion/drain |
| `hanlin-local-activity-cancel` | `PinkhaAnyNativeUITests/NativeLaunchTests/testHanlinActualHeldStreamStripThenOriginalStop` | Additional scope: actual held original stream, original Stop action, real peer transport close, idle/drained strip absent, exact source document retained and cold reopened; never six-round completion |

All use the original 600-second Hanlin execution allowance and original
enumeration/command budgets. One method runs per invocation. The existing
original launch helper routes the unified host through Heart's original Settings
and checks that the root engine selector is absent. On the fresh simulator the
adapter first runs the original compiled App preparation method to create the
required Heart account, verifies its actual enumeration/xcresult and reads its
private native fixture receipt. This preparation is recorded separately from
NativeLaunch acceptance. No engine preference or NativeLaunch fixture is injected.

The original two methods still do not accept Settings placement or the activity
strip. The selected-context helper now creates a provider through the original
secure form/Keychain writer, creates an online model with tools enabled, and
selects it through the original picker. It sends no capability probes and
preserves the exact original six-request HTTPS/SSE fixture.

Only an actual successful additional `hanlin-original-settings` invocation may
set `originalAISettingsAccepted=true`; the receipt narrows that claim to the Any
root Settings route, not a retained mounted editor. The producer and source
checks never set that flag. `activeOnlyStripAccepted` remains false: the original
consent form uses modal accessibility, and the original fixture flushes quickly.
The two separately named held-stream scopes below supply positive local activity
coverage only after actual successful UI execution. Each result has its own
completion/cancellation flag; neither alone closes all activity, external lease,
appearance or P0 requirements.

The original Bookmark method rejects unified hosts. MiniApps requires a real
qualified companion; accessibility/VoiceOver require their original signed
invocation/context and device-setting observations. The archive-picker method is
diagnostic observation only. These are compiled unchanged but are not silently
run, skipped, repurposed or claimed by the focused Hanlin result.

## Original projection compatibility

The current NativeApp project SHA256 is
`cc85388245bab917f0fecf4fa9be2a1001be390d11e0ea1959fed8515483e0be`.
The original generator still admits its original project SHA256
`7282befe3104df28a3e0f5feef05a018bc515c68cf443307de65dbe977e33532`.
That exact historical project is retained as `original-native-project.pbxproj`,
from commit `e540cd7e01b497f1b3173ae2e68b43ade0b00b6f`, Git blob
`71dd1da326eeadbbd49b217eee94c073d56b7560`.

Of the 18 source objects chosen by the original projection, 17 are byte-identical
in the current project. The project object differs only in `packageReferences`,
which the original generator removes completely. The adapter proves equality of
all selected objects after precisely that original removal, and of the original
project header/trailer. It then executes the unchanged generator on its exact
historical input. No original hash constant is changed; no generated object is
patched. The original History file and scheme are copied intact. The NativeLaunch
successor is copied from the exact adapter commit with its full-file pin and
byte reconstruction proof; no generated project object is patched. Four empty workspace directories created by Xcode are staged before the
full input inventory, just as in the V3 general producer; no changed input is
ignored afterward.

## Producer

The App checkout remains at its actual compiled commit. Copy this adapter and
the exact sibling `Tools/PinkhaV3UIAcceptance/current_ui.py` from the adapter
commit to a private tools directory, preserving their relative layout. The
actual App Git object store must contain the adapter commit; source reads use
that commit without checking it out over the App.

The explicit paired UI source is
`c0480dad97545594ac4c92a7f2afd57c6e562b66`, the normal merge of the unchanged general guard
source `d2c9635dcc570e3c37bbf18f7b0516087b9417ce` with App `c821f0c60a640cb2f6e8771919edcc700461caa9`.
All historical d2/36d/2248 producer and dependency contracts remain intact.
The imported `current_ui.py` must
equal its committed bytes (SHA256
`b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88`).
This successor preserves the direct NativeApp UI producer and adds admission of
the original managed App producer with separately observed Xcode child,
mac-storage source, running lease, environment and closure evidence. A wrapper
process is not relabeled as a direct Xcode process. The App producer must still
finish successfully and provide its actual signed Products and descriptor;
BFT07's exit 65 remains a failure. History, original App preparation, all original method bodies, fixtures and
result requirements are unchanged. NativeLaunch changes only through the exact
catalog helper / additional Settings and activity scopes admitted above.

Before cloning any App products, the original `bind_dependency_producer`
joins the observed SDK/Heart inventories and marker to that same successful
App BFT result: all four before/after hashes, both unchanged flags and the
original SDK marker must match. The later physical dependency readback remains
required; an unrelated inventory or successful build cannot satisfy this join.

Python 3.11 or newer with a working `hashlib.file_digest` is required before
source work. The same checked interpreter (`sys.executable -B`) runs the
unchanged original SDK checker through `current.check_original_sdk`, preserving
its arguments and 120-second allowance. The observed Python runtime is recorded
in source pairing and the SDK-check receipt. A system Python 3.9 is rejected;
the original installer is not patched to accommodate it.

After the build owner allocates an actual Apple host and budgets:

```bash
python3 -B Tools/PinkhaV3NativeUIAcceptance/produce_ui.py \
  --source-root "$APP_SOURCE_ROOT" --app-source "$APP_SOURCE_SHA" \
  --ui-source "$ADAPTER_SHA" --root "$FRESH_NATIVE_UI_BUILD_ROOT" \
  --resource-limits "$CURRENT_LIMITS_JSON" --jobs 2 \
  --developer-dir "$ACTUAL_DEVELOPER_DIRECTORY" --xcode-version "$ACTUAL_XCODE_VERSION"
```

All shell variables above must be actual owner-provided paths/identities. There
are no sample success receipts. The limits file has the same five required
positive integer fields as the current V3 adapter: maximum elapsed seconds,
minimum free disk bytes, maximum new disk bytes, minimum host free RAM bytes and
maximum owned-process RSS bytes. The original 2 GiB disk floor remains mandatory.
At most the original four compiler jobs are admitted.

The producer retains its own code, general controller, environment captured
before Popen, original started/terminal ledgers, full source-copy inventories,
actual toolchain observations, xcodebuild log, xcresult and Products inventory.
It reports only `PASS_NATIVE_UI_BUILD_ONLY` or `FAIL_NATIVE_UI_BUILD`.
Compilation of the unchanged NativeLaunch source on Xcode remains a real gate;
portable Python controls are not compiler or native acceptance.

## Admission and execution

Use an actual current V3 Stage1 admission only as a source of its unchanged App
producer/dependency pins and toolchain. The composer rejects a failed App BFT,
does not reuse its Stage1 runner/fixture, and creates a fresh separate record:

```bash
python3 -B Tools/PinkhaV3NativeUIAcceptance/prepare_admission.py \
  --base-admission "$ACTUAL_V3_ADMISSION" --base-admission-sha256 "$ACTUAL_V3_ADMISSION_SHA256" \
  --native-ui-build "$FRESH_NATIVE_UI_BUILD_ROOT" --ui-source "$ADAPTER_SHA" \
  --stage hanlin-consent --appearance light \
  --resource-limits "$CURRENT_NATIVE_EXECUTION_LIMITS_JSON" --output "$NEW_NATIVE_ADMISSION"

python3 -B Tools/PinkhaV3NativeUIAcceptance/run_ui.py \
  --admission "$NEW_NATIVE_ADMISSION" --admission-sha256 "$NEW_NATIVE_ADMISSION_SHA256" \
  --root "$FRESH_NATIVE_EXECUTION_ROOT"
```

`--admission-only` performs actual App/UI/source/dependency/signature/runtime
admission and product cloning but creates no simulator and runs no test. Its
result is explicitly not acceptance.

The execution checks current original SDK marker and complete installed
inventory, original Heart receipt/inventory, current source versus actual App
producer inventories, original code signatures, exact produced xctestrun,
private APFS product copies and original/copy integrity afterward. It accepts
only the actual current SDK inventory when its verified marker and both retained
dependency captures bind the same bytes. The historical SDK502 count27,533 is
not an expected count for SDK58. It does not synthesize or rewrite installer/native
receipts. It invokes the unchanged SDK `--check`.

Runtime remains the original iOS 27.0 / build 24A434, arm64, original iPad Pro
13-inch M5 12GB type. Each invocation creates a fresh owned simulator, installs
the admitted App, completes the original Heart preparation, installs the
NativeApp runner, observes installed code carriers, retains
private native data, then shuts down and confirms only its own simulator. It
does not delete another simulator or reuse an already active one.

For the original selected-context method, `HanlinProviderFixture/fixture.py` starts
its unchanged finite loopback HTTPS provider. The two activity methods instead
start `activity_fixture.py`, which pins and reuses that original module/protocol
and changes only timing in a separately declared test-owned subclass. The exact original runner environment has
five fixture keys; the certificate is installed only in the new owned simulator.
Actual App credentials are not used. Provider values stay in the 0700 private
directory. Public binding records contain names/fingerprints, never tokens.
The provider's PID/birth/group is observed for combined RSS accounting, and its
own original stop routine verifies child exit and closed listener. Generic
cleanup does not acquire signal authority over that detached provider.

Execution requires exact original compiled enumeration, one matching method in
actual xcresult, 1 passed / 0 failed / 0 skipped, and the same owned arm64 device
with the exact original iOS Simulator platform, OS version and OS build.
Incomplete results, resource stops, missing provenance, mutated source/products,
SDK mismatch, signature failure or cleanup failure remain failures. Raw results
are retained even when another phase failed. No full suite, visual-parity,
physical-device, release or TestFlight acceptance follows from one method.

## Portable controls

```bash
python3 -B Tools/PinkhaV3NativeUIAcceptance/test_native_ui.py
```

These controls exercise the actual original projection, binder, enumeration and
result parser against source bytes pinned to the App commit. Negative controls
reject changed project/scheme, wrong app/target/selector, skips, duplicate/wrong
results, wrong device, failed producer, live producer groups, extra build
settings and provider-identity reacquisition. They do not run Swift or Xcode.

## Current catalog helper and Settings successor

The frozen App remains c821. The separate Native UI successor replaces only
`configureHanlinThroughNormalFields` plus its new private UI helpers, and adds
`testHanlinCatalogSettingsStayInsideOriginalAnySettings`. The original 28 methods,
all fixture declarations, History, projection, binder and parser remain intact.
`CATALOG_SETTINGS_SCOPE.json` records the full-file SHA and exact reconstruction.
The original endpoint/model/key legacy view remains unmounted and untouched.

Provider/model configuration uses the actual original forms, secure credential
control, saved original provider choice, tools switch and original model picker.
Capability probes are never invoked against the original six-round fixture.
A missing, ambiguous or unreachable native control is a failure. Native keyboard,
picker and sheet reachability remain runtime gates, not source-review results.

The added Settings method verifies the existing Any root route and original
Models/Providers panels, one original dismiss action per panel, and idle-only
strip absence. It does not claim retained mounted editor or positive activity.
The separate held-stream scopes below cover positive activity; no modal
accessibility tree is treated as proof of the strip behind the consent form.

All Swift compilation, Native UI build and runtime results for this successor
are **NOT_RUN** until their original Apple producers execute successfully.

## Separate actual-stream activity scopes

`activity_fixture.py` does not replace the existing fixture files or change the
App. It pins original `fixture.py` d0ca3d25 and `protocol.py` 7f43edc5 from the
frozen App. It reuses the original function code objects and class inheritance,
with explicit module-context binding to the actual wrapper entrypoint for
spawn, child receipt and stop identity. The original listener, TLS, credentials,
private config, request validation, six-round `Protocol`, response bytes and
stop/closure functions remain original. The activity subclass adds only three
authenticated control routes on the same owned listener: arm, status and release.
Its original-source context environment is scoped to provider commands, restored
on success/failure and explicitly excluded before invoking XCTest. The original
five runner-only fixture keys remain exact; no App launch flag is added.

Arm is one-time, before the first request, after the original scenario is
registered. The first original SSE event is flushed on the actual TLS socket
before the provider reports `held`. The hold is bounded by a fixed 30-second
monotonic deadline and cannot be reset. The completion scope can release once;
the cancel scope has no release override. Cancellation requires actual peer EOF,
TLS close or TCP reset while the owned provider is not being stopped. Generic
read errors, timeout, owned cleanup and unexpected client input fail. The
application must perform its original Stop action and complete its drain.

The additional Swift methods assert exactly one non-button local activity line,
three physical pixels using the actual screenshot-to-application scale, above
the original chat navigation, without overlap with original Stop/Close controls.
The real controls must remain hittable. Geometry, safe provider state and actual
owned screenshots are attached. No consent modal is used for positive AX proof.
Idle and completed/drained states must have neither the line nor Stop.

Completion retains every step/assertion of the original six-round selected-
context method, including denied/allowed read, separate cancelled/approved
creation, native receipt, exact Unicode/object identities and cold reopen.
`verify-activity-completion` first runs the original full six-round verifier.
Cancellation uses `verify-activity-cancel`; it preserves the original raw
`response_delivery_failed` / phase 1 / zero delivered responses and requires a
separate real client-close witness. That failure is not rewritten as original
completion. Native XCTest must still pass the distinct cancellation method.
Both provider and actual xcresult must pass, and owned cleanup/inventory checks
must close, before the matching local-activity flag can be set.

Run either new stage with the same producer/admission commands above, substituting
only its explicit stage name and fresh owner-provided evidence root. Both need
new NativeApp UI build output from this exact adapter commit; the prior 0eaf
runner cannot supply these compiled selectors. App c821 and SDK58 remain frozen.
There are no additional App/SDK builds in this adapter. The 600-second original
method allowance, original 2 GiB free-disk floor and owner-provided total resource
caps remain enforced, including the witnessed provider process RSS.

Portable timing checks use actual owned loopback TLS and original CLI child
start/stop, including full original six-round body equality and cancellation
separation. They are not Native or Apple results:

```bash
PINKHA_ACTIVITY_ORIGINAL_FIXTURE_ROOT="$ACTUAL_APP_SOURCE/Tools/AnyEngineValidation/HanlinProviderFixture" \
  python3 -B Tools/PinkhaV3NativeUIAcceptance/test_activity_fixture.py
```

`HELD_ACTIVITY_SCOPE.json`, `HELD_ACTIVITY_CONTROLS.json` and accompanying raw logs
under `docs/validation/20261213-v3-native-ui/` record the exact source and actual
portable results. Historical catalog receipts remain unchanged. The current
Swift compilation, UI build, live AX/geometry and both runtime methods remain
**NOT_RUN** until the original Apple producer and runtime gates succeed.
