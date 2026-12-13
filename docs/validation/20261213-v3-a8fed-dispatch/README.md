# Current a8fed App174 and first four UI configurations

This separate package binds App `a8fed5eafe7cf4095d087ed4ef913debdba51c3f`
to UI `c34cde781f0d0d548450fb801d646d6d2bfc7c94`. It creates an App row only
after actual successful BFT and physical return. `ROW_CREATED_NOT_ADMITTED` and
`COMPOSED_NOT_ADMITTED` remain preparation states. The original consumer still
performs all physical source/dependency, producer, Products, signature, SDK,
runtime, exact enumeration/result and owned cleanup checks.

## Exact inputs

| Input | SHA256 |
| --- | --- |
| App174 plan, 22,304 bytes | `1aa04bbc6bab60a862011559bd857cebade360d8577141d459962d5695466f71` |
| Original App174 controller, 12,426 bytes | `3cb8351c71472beeb2da8bef3ea53f7702816206ea3c12b586656b81a43d2bb1` |
| Original current UI API, 66,732 bytes | `b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88` |
| Original dependency capture | `911ffb8b7148be19b3897a329249703a5b634de96c033928dde37f1bd2370cde` |
| Shared SDK transition helper, 13,786 bytes | `902582278d2f10a1901cd14a66ce1bad8829ac891ef1ab73f9691313313b7d18` |
| Current consumer qualification | `c89a95a67ead952e4b7a86a90f5fd97473dda3f8d103c1bcdf7991e0f36a7d32` |
| Preserved e1f2 consumer qualification | `3b7844641e8558cbb07f18f7976abdff19ad271abb42c3159e47f9ff10490418` |
| Preserved c821 producer qualification | `e66e75a1c222a465fea2165076d140ebbdc26f3d975ff073e4d545a056391d86` |

The helper is byte-exact from Lilach's commit
`c4d0dd3cf46d639d5fb5752c47f4271fa807c58c`. It verifies two actual source
intakes/returns, original check commands and outputs, 134 retained pins
(124 + 4 + 6), and BFT process/terminal bindings. Original SDK58 installation
on c821 and the subsequent e1f2 check remain separate unchanged records.
This does not infer an installer rerun, App success or UI acceptance.

The App174 controller is unchanged. Its plan changes only `source`; all 174
methods and nine source-file pins remain. The two new circular-inference
annotations and Footnote UI method are outside these selectors. Row/binder
changes are source-pair constants, the shared helper, plan pin and labels only.

## Actual UI50 build

Original UI BFT ended 2026-12-13 22:31:43 UTC, exit0 in 43.066 seconds, with
`PASS_UI_BUILD_ONLY`. All 15 input files matched before/after; App HEAD/tracked
files were unchanged. The runner includes the 49 old declarations and the new
Footnote method. This is not App or UI-method acceptance.

Private parent: `/Users/m1/builds/pinkha-v3-ayala-ui-49d39a71-a8fed5ea`.
Build directory: `ui-build01`. Descriptor:
`DerivedData/Build/Products/PinkhaPrebuiltUI_iphonesimulator27.2-arm64.xctestrun`,
4,909 bytes, SHA256 `05312fa8af79b5091b0343085dbc6b68df99e0b96ebd0624d75210d9446f0b5a`.

| Receipt under the private parent | Bytes | SHA256 |
| --- | ---: | --- |
| `ui-build01/RESULT.json` | 1,016 | `138c74223aee538fefe20958163947895e57bd934fe7e085600fb4cc5a7a9a65` |
| `ui-build01-admission/UI-BUILD-ROW.json` | 1,956 | `1d5a230216e018f0bd7a862a2ef3a36b58f1a374e4bba6c4ebfbe0f6439c0e27` |
| `ui-build01-admission/INDEPENDENT-RETURN.json` | 1,964 | `e320e636ff5e4a620abb465d3131414dcb2e25ef015312104caf30d30ac81ca6` |
| `ui-build01-admission/UI-BUILD-HANDOFF.json` | 2,850 | `84ec6892dff453698a8b6d5f46b4e24305e33490680146c8df786245dba51327` |

Five known PIDs/four groups and owned-path processes were absent twice. Own
future RAM/NEW are zero; source, Products and evidence remain protected.
Historical e1f2 UI7233 is not reused for this pair.

## Dispatch after actual App success

Use `/opt/homebrew/opt/python@3.12/libexec/bin/python3 -B`, Developer directory
`/Applications/Xcode_27.2.app/Contents/Developer`, original Debug-Anytype and
original iOS27.0/build24A434. The API may be read from the protected prior
controls, but its bytes must equal UIc34's Git object. No staging or source
fetch is performed while root's App build owns the workspace.

1. Run `create_app_build_row.py` with `--api`, `--source-root`, `--bft-root`,
   `--descriptor` from the successful actual BFT and a fresh private `--root`.
   Terminal, producer, source inventories and current transition are checked
   before original `shared.inventory` captures post-build Products.
2. Run original `capture_dependencies.py` after BFT against the actual App and
   original Heart copy receipt. Preserve its capture/pins and actual
   `xcrun simctl list --json`. Select an observed available device type and
   obtain current finite resource limits for the coordinated window.
3. Run `bind_admission.py` with `--api`, `--source-root`, `--bft-root`,
   `--app-row-creation`, `--dependency-capture`, `--runtime-inventory`,
   `--resource-limits`, each associated `-sha256` argument, `--configuration`,
   `--device-type` and fresh `--root`. For `app174`, add this package's
   `--app-plan`. For a UI configuration, add current `--ui-build-root` and
   `--ui-descriptor` above. Adjacent drafts are unbound and cannot be executed.
4. Run unchanged `app174-original-native.py --admission <actual file>
   --admission-sha256 <actual SHA> --plan <current plan> --api <exact b7c>
   --root <fresh root>`.
5. Run each UI admission directly with original `current_ui.py --admission
   <actual file> --admission-sha256 <actual SHA> --root <fresh root>`.
   Actual mode runs all admission gates; no extra admission-only clone is needed.

| Configuration | Family | App language | Appearance | Original device language |
| --- | --- | --- | --- | --- |
| `app174` | iPhone | en | light | Original App native lifecycle |
| `iphone-en-light` | iPhone | en | light | he |
| `iphone-he-dark` | iPhone | he | dark | en |
| `ipad-en-light` | iPad | en | light | he |
| `ipad-he-dark` | iPad | he | dark | en |

Original preparation, WAVE15_EDITOR fixture, startup binding, 300-second method
and 1,500-second UI-stage limits remain. `UI50_RUNTIME_ROWS.json` records finite
unadmitted proposals and original budgets for these four configurations and
seven Frontier lanes. Whole-run resource limits require a fresh observation;
the proposal reserves no capacity and supplies no UUID or App PASS.

Four configurations would be 16 UI executions plus four preparations, not full
parity. Frontier v2 adds 16 methods, including Footnote separately from Authoring6;
30 declarations still have explicit pending bindings. Native UI, Focus23/39,
App28, Ownership16, physical devices, Release and TestFlight remain separate.
Preservation and physical return precede each next admission.
