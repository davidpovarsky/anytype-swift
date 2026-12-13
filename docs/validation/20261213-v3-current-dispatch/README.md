# Bind current App174 and four Stage1 admissions

This is a separate source-only dispatch adapter for App
`c821f0c60a640cb2f6e8771919edcc700461caa9` and UI
`c0480dad97545594ac4c92a7f2afd57c6e562b66`. It does not change either source,
the original consumer, tests, fixtures, SDK or historical receipts.

## Inputs and order

1. Complete an actual App BFT and physical return. The prepared dispatch names
   `bft-attempt12`; the adapter accepts an explicit BFT root and validates its
   actual source, terminal, argv, producer, environment, inventories, A2UI and
   process return. No attempt number grants admission.
2. Run the published `create_app_build_row.py` from tooling commit
   `091233c0bcdd9217dab34787c38bd031ec74636c` against an actual descriptor emitted
   by that BFT. Its `ROW_CREATION.json` must say `ROW_CREATED_NOT_ADMITTED`.
   This records a fresh post-build Products inventory through original
   `shared.inventory`; no pre-build Products observation is inferred.
3. Run byte-exact c048 `capture_dependencies.py` after the App BFT, using the
   original `native-heart-copy.json`. It captures the actual SDK and Heart through
   their original inventory functions. Preserve `capture.json` and its four
   pinned files. The binder compares those inventories with the actual BFT
   before/after captures and invokes original `bind_dependency_producer`.
4. Preserve actual `xcrun simctl list --json` output. Select a device type which
   occurs exactly once in that inventory and belongs to the required family.
   The runtime must be available iOS27.0/build24A434. The actual consumer observes
   the inventory again before it creates its own device. No UUID is a binder
   input, and no simulator is created by this tool.
5. Supply the five original resource-limit keys from the current owner-approved
   live capacity observation. Compose one admission for its current execution
   window. A prior observation is not a reservation for a later phase.
6. For Stage1 only, also complete the current c048 UI-only producer and its
   physical return. Provide the actual UI build root and an exact descriptor
   listed by its `RESULT.xctestrun`. The historical d2/3be runner cannot qualify.

The source locations of the original tools are unchanged:

| Tool | Source | SHA256 |
| --- | --- | --- |
| current_ui.py | c048, Tools/PinkhaV3UIAcceptance | b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88 |
| capture_dependencies.py | c048, same directory | 911ffb8b7148be19b3897a329249703a5b634de96c033928dde37f1bd2370cde |
| produce_ui.py | c048, same directory | 10144b8603fb2288781a2ec0f186c6ff8a2b317de2a74695f068139ccb15f3a3 |
| app174-plan.json | root's original App174 plan | b65259190eedaa7af981f87b084713b12c3d75282e542e52981e06f64a98740d |

Use the observed Python3.12 interpreter and `-B`. The selected Developer directory
is `/Applications/Xcode_27.2.app/Contents/Developer`; runtime27.0 and toolchain27.2
are distinct facts. The fixed App SDK contract is
`58a3ade7353cc083263124730e246560eeb14daa`.

## Binder CLI

`Tools/PinkhaV3Dispatch/bind_admission.py` requires these explicit inputs:

- `--api`, `--source-root`, `--bft-root`, and a fresh private `--root`.
- `--app-row-creation` plus its exact `--app-row-creation-sha256`.
- `--dependency-capture` plus its exact `--dependency-capture-sha256`.
- `--runtime-inventory` plus its exact `--runtime-inventory-sha256`.
- `--resource-limits` plus its exact `--resource-limits-sha256`.
- `--configuration` and an actually listed `--device-type`.
- App174: `--app-plan` only, with the exact pinned plan above.
- Stage1: `--ui-build-root` and `--ui-descriptor` only.

Valid configurations and their fixed current scope are:

| Configuration | Device | App language | Appearance | Selection |
| --- | --- | --- | --- | --- |
| app174 | iPhone | en | light | App71 + Home88 + Settings5 + Creation10 |
| iphone-en-light | iPhone | en | light | Four c048 editor methods |
| iphone-he-dark | iPhone | he | dark | Same four methods |
| ipad-en-light | iPad | en | light | Same four methods |
| ipad-he-dark | iPad | he | dark | Same four methods |

The four methods come directly from the unchanged current API. Their original
preparation, original startup fixture binding, engine transition and cold reopen
assertions are not changed. The original consumer sets/reads the opposite device
language for each editor configuration.

The binder creates `admission.json` and `COMPOSITION.json`. The latter says
`COMPOSED_NOT_ADMITTED`; it records all input references and the composed
admission SHA256. It writes no `ready=true` or acceptance flag. All referenced
records are read again before output. Output is outside the App, both producer
roots and DerivedData. It does not clone or mutate retained Products.

Use the original App174 controller for the App174 admission. Use original
`current_ui.py --admission ... --admission-sha256 ... --root ...` for each editor
admission, directly in actual mode. A separate `--admission-only` clone pass is
not required: actual execution unconditionally runs all original admission,
physical source/dependency, product, signature and SDK checks itself. Each phase
still requires current capacity and physical return before the next one.

## Prepared drafts and validation

The adjacent `drafts/` files are planning data with `runnable=false` and
`ready=false`, actual rows/device type/resource limits left absent. Never pass a
draft to the original controller. The binder constructs fresh complete inputs
from actual records; it does not turn a draft into a claimed result.

Root Shira read the complete 16016-byte binder
`b540e49edb3d69df40da0ad2885057e0f850adb4e5b916948bed92dc38b8aa2d` and the affected
original API functions and reported SOURCE_CLEAR. Syntax parsing and CLI help
passed. No native execution or actual metadata composition has run in this
source preparation. The next validation is the exact binder invocation on a
genuine successful current BFT and current UI BFT where applicable.

Four successful editor configurations would mean16 selected UI executions plus
four original preparations. They do not accept the full UI frontier, physical
devices, provider activity, Release, signing or TestFlight. The separate current
focus23/39 profile is outside this adapter and outside App174.
