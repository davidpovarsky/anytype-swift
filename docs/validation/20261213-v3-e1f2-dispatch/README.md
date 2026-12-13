# Current e1f2 App174 and first four UI configurations

This version binds App `e1f2ad9c880860df873379aac8c264428bffcc95` to UI
`32017f43ab8b8c659c3834c63e5f04ddfeb47f80`. It adds separate dispatch tools;
the App, SDK, historical controllers and receipts are unchanged. Actual App and
current UI acceptance remain NOT_RUN until their real producers and consumers
finish successfully. No source proof in this directory grants product parity.

## Source and SDK qualification

All 15 UI input blobs, modes and bytes are identical to c048. The normal UI merge
preserves both histories and the original `validate_ui_pairing` passed against
the exact Git objects with `productSourceDelta=[]`. This permits reuse of the
source and original generator. It does not reuse a c048/d2 build receipt for a
new source pair. `produce_ui.py` makes its own fresh source copy and records the
actual current pair; no historical source-copy JSON is rewritten.

The App174 plan differs from the original b652 plan only in its `source` field.
Reversing that replacement restores the exact original bytes. All 174 selectors
and all nine test files were compared against e1f2 Git objects and c821; all are
unchanged. The original App174 controller is copied byte-for-byte, including
its class mapping, `()` selectors, exact enumeration, result/runtime checks and
owned lifecycle. The physical compiler and runtime determine the actual result.

| Input | Exact SHA256 |
| --- | --- |
| App174 plan, 22304 bytes | d120f46e04a1887f7d8b26eda1aff314f888a112b06e742075a320c3b0d865a2 |
| Original App174 controller, 12426 bytes | 3cb8351c71472beeb2da8bef3ea53f7702816206ea3c12b586656b81a43d2bb1 |
| Original current_ui, 66732 bytes | b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88 |
| Original UI producer, 10361 bytes | 10144b8603fb2288781a2ec0f186c6ff8a2b317de2a74695f068139ccb15f3a3 |
| Original dependency capture | 911ffb8b7148be19b3897a329249703a5b634de96c033928dde37f1bd2370cde |
| Current SDK consumer qualification | 3b7844641e8558cbb07f18f7976abdff19ad271abb42c3159e47f9ff10490418 |
| Original c821 SDK producer qualification | e66e75a1c222a465fea2165076d140ebbdc26f3d975ff073e4d545a056391d86 |

The explicit `sdk_source_transition.py` checks the new qualification type,
original c821 installer source and `originalInstallerRerun=false`. It verifies
that all 124 original receipt pins and all other original producer fields are
unchanged, and that the four added refs are the actual e1f2 source intake,
publication and original SDK check stdout/stderr. The original SDK58 marker
`a410bcdb...` and 27534 entries remain fixed. This does not infer an App build
from the SDK result.

It also pins the actual source intake `c6d13a9a...`, independent command return
`9aeae178...`, source publication `5c82b77f...`, the 16-path Git delta and the
current SDK check command. The actual BFT process and terminal must bind the
current and original qualification hashes and the source transition. The BFT
root is explicit; an attempt name is not an acceptance condition. A subsequent
build of this same source can use the same genuine consumer transition if its
own producer records all the required bindings. No historical record is edited.

## Actual dispatch order

Use Python `/opt/homebrew/opt/python@3.12/libexec/bin/python3 -B` and Developer
directory `/Applications/Xcode_27.2.app/Contents/Developer`. App configuration is
Debug-Anytype; the original simulator runtime is iOS27.0/build24A434.

1. Preserve the actual successful App BFT, its physical return and the real
   `.xctestrun` listed in `RESULT.xctestrun`. Run this directory's
   `create_app_build_row.py` with `--source-root`, `--bft-root`, `--descriptor`,
   `--api` and a fresh private `--root`. The API must be the exact b7c file from
   UI32017. The row helper rejects unsuccessful/incomplete builds before the
   original post-build `shared.inventory` capture. Its output uses schema
   `pinkha-v3-current-consumer-app-row-creation-v1` and status
   `ROW_CREATED_NOT_ADMITTED`.
2. Run original `capture_dependencies.py` after the App BFT with the original
   Heart receipt. Preserve its actual capture and four pinned files. Preserve
   actual `xcrun simctl list --json`; select only a listed available device type.
   No device UUID or fixture ID is supplied by the dispatch adapter.
3. Supply actual finite resource limits for the current execution window. Run
   `bind_admission.py` with `--api`, `--source-root`, `--bft-root`,
   `--app-row-creation` and its `--app-row-creation-sha256`,
   `--dependency-capture` and its SHA256, `--runtime-inventory` and its SHA256,
   `--resource-limits` and its SHA256, `--configuration`, `--device-type`, and a
   fresh private `--root`. For `app174`, also supply `--app-plan` from this
   directory. For a UI configuration, instead supply the actual
   `--ui-build-root` and `--ui-descriptor` after a current UI BFT.
4. The binder creates `COMPOSED_NOT_ADMITTED` and rereads every reference. Run
   the unchanged `app174-original-native.py --admission <actual file>
   --admission-sha256 <actual SHA> --plan <current plan> --api <exact b7c>
   --root <fresh execution root>`. It repeats physical source/dependency,
   producer, Products, signatures, original SDK check and actual runtime gates.
5. Run each Stage1 admission directly with original
   `current_ui.py --admission <actual file> --admission-sha256 <actual SHA>
   --root <fresh execution root>`. A separate admission-only Products clone is
   unnecessary: actual mode unconditionally performs the same original gates.

The five adjacent drafts have `ready=false`, `runnable=false` and absent actual
rows, resource limits and device type. They must not be submitted to a consumer.
The binder produces complete inputs from actual observations, not from a draft.

## Original UI-only producer

Stage byte-exact original runtime tools from UI32017 in the private controls
directory. The proposed private parent is
`/Users/m1/builds/pinkha-v3-ayala-ui-49d39a71-e1f2ad9c`; live App source stays at
`/Users/m1/builds/pinkha-shira-v3-49d39a71/source`. Do not change its HEAD or any
active App source/cache. Retain all prior c048 source preparation and failures.

After an owner-coordinated current capacity observation, the original producer
arguments are:

```text
-B <exact produce_ui.py>
--source-root /Users/m1/builds/pinkha-shira-v3-49d39a71/source
--app-source e1f2ad9c880860df873379aac8c264428bffcc95
--ui-source 32017f43ab8b8c659c3834c63e5f04ddfeb47f80
--root <fresh private UI attempt directory>
--resource-limits <actual current five-key limits JSON>
--jobs 1
--developer-dir /Applications/Xcode_27.2.app/Contents/Developer
--xcode-version 27.2
```

It builds PinkhaPrebuiltUI only and creates no simulator. The preceding d2/3be
original producer took 38.42 seconds and retained about102.23MiB. Its2GiB RSS and
2GiB NEW figures were caps, not measured peaks or a new reservation. A current
cofit observation must include all current App-owned PIDs, their RSS, pressure,
disk/peer forecasts and remaining App RSS headroom, plus the UI and OS budgets.

| Configuration | Family | App language | Appearance | Original device language |
| --- | --- | --- | --- | --- |
| app174 | iPhone | en | light | Original App native lifecycle |
| iphone-en-light | iPhone | en | light | he |
| iphone-he-dark | iPhone | he | dark | en |
| ipad-en-light | iPad | en | light | he |
| ipad-he-dark | iPad | he | dark | en |

Every UI configuration selects the unchanged four original editor methods:
direction/back, multi-block typing, document sources search, and actual engine
switch with document retention/cold reopen. The original App preparation,
WAVE15_EDITOR fixture, actual startup binding,300-second method and1500-second
UI stage limits remain unchanged. Complete physical return and fresh capacity
are required between configurations. Four successful configurations would be
16 selected UI executions and four preparations, not full UI parity. The other
45 Stage1 methods, Native31+History1, focus23/39, physical devices, Release and
TestFlight remain separate scopes.

## Source validation

Shira read the complete9ae1581f transition module and the row9995f0a9/binder
c347c746 deltas against their original sources and reported SOURCE_CLEAR. Four
portable controls passed on preserved actual SDK/intake bytes: current binding,
historical/relabelled qualification rejection, missing producer binding
rejection, and omitted/extra Git delta rejection. Their process/terminal inputs
are explicitly synthetic unit inputs and are never published as BFT receipts.
The next validation is the real row/binder invocation after an actual current
App success. Native/UI tests and signatures are NOT_RUN in this source delivery.
