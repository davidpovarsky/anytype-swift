# c048 / c821 UI dispatch handoff

Status: SOURCE_PREPARED_ONLY. This document and the adjacent JSON are dispatch inputs.
No App build, c048 UI build, simulator, test, signature verification or release is
accepted by this handoff. Every admission draft has runnable=false and incomplete
actual fields. It must not be passed directly to current_ui.

## Exact source pair and narrow delta

- App: c821f0c60a640cb2f6e8771919edcc700461caa9.
- UI: c0480dad97545594ac4c92a7f2afd57c6e562b66, normal parents d2c9635d + App c821.
- SDK source: 58a3ade7353cc083263124730e246560eeb14daa, through the current App contract.
- Current controller: 66732 bytes / b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88.
- UI producer: 10361 bytes / 10144b8603fb2288781a2ec0f186c6ff8a2b317de2a74695f068139ccb15f3a3.
- Stage1 tree: 39f0e75167453c137715d7141d03a2ceb69e53eb, all 15 inputs pinned in the JSON.
- Four-method Stage1 source: 109801 bytes / 6294e42fd67d6b41216cc5f30a5239362044f1500126dc7f0a91c0cd8868ded4.

The original validate_ui_pairing already passed on these exact GCP Git objects.
It is invoked again on the actual Mac checkout by producer and consumer. The App
must be the ancestor, and the only differences are the four UI-only Swift files,
Tools/PinkhaV3UIAcceptance and the existing stage1 validation documentation.
ProductSourceDelta remains empty. The original disposable startup suffix is
unchanged. Compiler allowances remain the exact nonisolated setup helpers,
NSCoder.string(for:) geometry expression and MainActor async teardown hook.

The controller and all Stage1 bytes are unchanged from d2. The earlier d2/3be
UI BFT is historical only: no process, result, source-copy, descriptor, signature
or Products pin from that run may populate a c048 admission.

## Stage the current producer after the root resource handoff

Planned private parent (not observed or created on Mac by this preparation):
/Users/m1/builds/pinkha-v3-ayala-ui-49d39a71-c0480dad

Source remains frozen at:
/Users/m1/builds/pinkha-shira-v3-49d39a71/source

Root should include the c048 branch in its existing App fetch:
refs/heads/codex/chatgpt-wave15-v3-ayala-ui-c821-20261213.
Do not run a second concurrent Git mutation on the shared App checkout.

Read each tool with git show c048:Tools/PinkhaV3UIAcceptance/<file> into the
private control directory and verify readback against the exact Git bytes and
JSON pins. Runtime tools are current_ui.py, produce_ui.py, prepare_ui.py and
capture_dependencies.py. This is a file copy, with no checkout or HEAD change.
Apply the existing owned workspace storage markers before the build, outside
the fresh attempt root. Enter only with live capacity and an explicit finite
resource-limits JSON; the command in CURRENT_C821_DISPATCH.json uses jobs=1.

The exact producer argv is recorded in the JSON. Its executable is
/opt/homebrew/opt/python@3.12/libexec/bin/python3 with -B. The selected Developer
directory is /Applications/Xcode_27.2.app/Contents/Developer, version 27.2.
The original producer creates a fresh attempt01, copies 15 actual UI inputs,
replays the original ui_only_project generator and executes one UI-only BFT.
It does not create or boot a simulator and does not build Anytype.

Use the five exact resource keys:
maximumElapsedSeconds, minimumFreeDiskBytes, maximumNewDiskBytes,
minimumHostFreeRAMBytes, maximumOwnedProcessRSSBytes. The values remain absent
until the live admission. The original 2 GiB disk floor is a minimum, not a
replacement for peer reservations. Prior d2 duration or caps do not reserve
current host capacity.

## Create the actual App row after BFT11

The separate create_app_build_row.py is a delivery helper, not a replacement
controller and not a reason to change the frozen UI source c048. Run its exact
published bytes only after actual BFT11 completion. Its arguments are:

- --source-root: the frozen Mac App checkout above.
- --bft-root: /Users/m1/builds/pinkha-shira-v3-49d39a71/bft-attempt11.
- --descriptor: an actual absolute Products-root .xctestrun from that RESULT.
- --api: the byte-exact private current_ui.py copied from c048.
- --root: a fresh owned output directory outside App source and DerivedData.

Invoke with the same explicit Python3.12 -B. The helper refuses unsuccessful or
incomplete terminal receipts before scanning Products, including missing final
source/SDK/Heart/A2UI captures or physical return. It uses the original
validate_terminal_build and validate_build_provenance, validates the producer's
frozen SDK qualification hash, and records a new post-build Products observation
through original shared.inventory. It rechecks every pinned receipt before
writing app-build-row.json. It never rewrites BFT11 or a historical receipt.

ROW_CREATION.json says ROW_CREATED_NOT_ADMITTED. App/UITest execution,
signature verification and original Product admission remain NOT_RUN. The row
is eligible input for the original admit_build; that API must still validate
managed physical source, current Products, private clone, compiled descriptor and
producer provenance before any test starts. Consumer codesign verification and
the original SDK --check also remain mandatory.

BFT11 does not itself write product-inventory.json. Its fresh inventory is
therefore explicitly AFTER_ACTUAL_BFT_RETURN. Do not call it a pre-build capture.

## Bind the new UI BFT row

After successful c048 produce_ui, pin the actual files in its own attempt root:

| Row field | Actual producer file |
| --- | --- |
| process | process.json |
| result | RESULT.json |
| log | xcodebuild.log |
| sourceBefore | source-inventory-before.json |
| sourceAfter | source-inventory-after.json |
| productInventory | product-inventory.json |
| producerCode | producer.py |
| environment | build-environment.json |

Each pin is exactly {path, bytes, sha256}, read from the actual regular unaliased
file. Choose descriptorRelativePath and descriptorSHA256 from a real file
listed by that attempt's RESULT.xctestrun, directly inside its Products root.
Do not assume a filename solely from the SDK version. The consumer verifies
that the actual build project is the replayed UI copy, not an App project.

SDK and Heart input rows use BFT11 before/after files and the actual original
SDK58 marker / native-heart-copy.json. All four dependency inventory hashes and
the SDK marker must match BFT11 RESULT through bind_dependency_producer.
No current marker may be substituted for another build's producer capture.

## Four actual configurations

| Name | Family | App language | Appearance | Original device language |
| --- | --- | --- | --- | --- |
| iphone-en-light | iphone | en | light | he |
| iphone-he-dark | iphone | he | dark | en |
| ipad-en-light | ipad | en | light | he |
| ipad-he-dark | ipad | he | dark | en |

Each uses all four original method names in the JSON, including engine switch
and cold reopen. The original preparation is exactly:
AnytypeTests/PinkhaStage1AcceptancePreparationTests/prepareRealApplicationState().

Fill only actual build/dependency rows, live resource limits and a deviceType
returned by the actual simctl inventory. The original runtime is iOS27.0,
build24A434, arm64. The controller separately observes Xcode27.2. Device UUID,
fixture IDs, preparation results and startup binding must be produced live by
the original lifecycle; none are input placeholders.

For each completed, canonical admission, preserve its exact bytes and SHA256.
Run current_ui.py directly with:
--admission <actual file> --admission-sha256 <actual SHA256>
--root <fresh actual execution root>, without --admission-only.

The actual execute() call unconditionally validates both terminal producers,
toolchain, source pairing, physical dependencies and their producer binding,
both original admit_build calls, private Products/descriptor integrity, UI source
replay, code signatures, original SDK check and the installed runtime. Only
after all these guards does it branch on admission_only. Direct actual execution
therefore preserves every guard and avoids a second private clone/hash pass.
No successful admission-only receipt is a prerequisite in the original code.

The separate --admission-only mode remains available for a concrete diagnostic
need, on its own fresh root; PASS_CURRENT_SOURCE_PRODUCTS_NOT_ACCEPTANCE is not
a test result. It is not part of the default four-configuration dispatch.

Execute the four configurations sequentially, observing physical return and
current capacity between them. Existing consumer.create(editor=True)
creates the owned simulator, observes opposite device language and appearance,
installs the actual App and UI runner, and runs the original preparation.
startup_environment then binds the real fixture bytes, invocation/result,
admission, code carriers and owned simulator. The local run identity is not a
GitHub Actions run ID.

The original UI stage allows 300 seconds per method and 1500 seconds for the
four selected methods including its batch allowance; preparation is 600 seconds.
The whole-controller finite resource budget must also cover admission,
enumeration, startup and return. Do not silently raise method allowances or
relax selectors to meet that outer budget.

Acceptance requires exact enumeration, four selected method results, zero skips,
actual runtime/device proof, preserved private witnesses, unchanged cloned
Products and returned owned groups. The controller preserves and shuts down only
its own new simulator; it never deletes or erases any device. A failure keeps
its original evidence and requires a concrete diagnosis before a successor.

Four successful configuration results mean 16 selected UI method executions and
four original preparations. Each receipt still states releaseAccepted=false and
fullMatrixAccepted=false: these four editor scopes do not stand in for Hanlin
active-strip tests, all UI suites, a physical device, signing or TestFlight.
