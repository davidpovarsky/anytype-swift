# Official Anytype: closed iPad runtime reference

The unchanged official Anytype App ran on a fresh iPad Air 11-inch (M3) Simulator. This packet preserves **46 native UI actions, one finish command, 44 original screenshots, all exact commands/AX results, and the closed xcresult**. The reused external XCTest driver completed one case with **0 failures and 0 skips**. That operational result does not convert the observed product mismatches into a pass.

## Observed result

| Original UI operation | Actual observation | Evidence |
| --- | --- | --- |
| Channels / Home → original Page | Original Home, Welcome Page, Page type chooser, title and title-to-body Return were reached. | 009–014 |
| Hebrew + niqqud + emoji in body | Original two-block Copy and Properties Paste expose the full submitted Hebrew line byte for byte. | 015, 022, 023, 033; raw/ipad-copied-body-exact.json |
| English body and caret | After submitting `English block 123 — native editor.`, existing screenshot 017 already shows `native edior.` and the caret before `r.`. The cause remains unresolved. | 017; exact native Copy/Paste 033 |
| Return / backspace | Return split the existing `r.` suffix into a new native block. Backspace merged the blocks. The filename `019-empty-block-ready` records the controller's intended check; its actual result is **not empty**. | 018–020 |
| Selection / Copy / Paste | Original Actions selected two body blocks, Copy completed, and native Properties Paste exposed the actual full text. No word-level selection claim. | 021–023, 032–033 |
| Original Add Property | Original Properties → Settings → Plus → Text created `Reference Input`; the same Hebrew input passed through the original property field. | 025–035 |
| Cold reopen / light / dark | Cold relaunch returned Home, the original Page reopened, and light/dark views were captured. The property value after cold reopen still equals the full Hebrew input. | 036–045; raw/ipad-full-hebrew-property-exact.json |
| Navigation anomaly | The identified search-result button tap at 039 did not navigate, including settled 040. The subsequent tap on the visible title coordinates at 041 opened the exact Page in settled 042. Both outcomes remain retained. | 039–042 |

The exact copied body was:

```
שָׁלוֹם עולם 👩🏽‍💻 — בדיקת עברית
English block 123 — native edior.
```

There is a trailing LF. Its UTF-8 SHA256 is `268dd39372fd8b23d0e1a7d50c82300f828acdf59202bdb69570ce0819bcf5b8`. The full submitted Hebrew line has 31 Unicode scalars, 34 UTF-16 code units, and SHA256 `d920d5c448a61a8025173d6a72e8f4a5b1cff6c0546cd127bcb6ff50f673bab6`. No normalization or stripping was applied.

## Actual source and toolchain

- Official repository: `anyproto/anytype-swift`, commit `7f4faf14b1d14274564a182c223d408527ce028f`, tree `2f4820e7fe82f7b4605dbb2458b61e1027d7bbe3`. The historical mapping used `d857b23e…`; these are different input versions.
- Published Heart release `v0.51.14-nightly.20261201.1`, asset `815533576`, original archive SHA256 `81666bf58f2a1f0e657b3cc60210b215d99cf67211ea1a62f2c2ebdafd98b745`.
- The existing Mac1-built App was transferred to Mac2. Its archive is 181,115,105 bytes / SHA256 `4d01aa27a84a15547cdd0fb4e6b4527565017db3654e4ec572120f7fb3be2296`. All 1,041 App entries, data, types and modes match the original manifest. Native `codesign --verify --deep --strict` passed for App and runner.
- Source build and Mac2 consumer use Xcode 27.0 / 27A266a. Apple's prebuilt XCTest runner embedded by Xcode reports 27A252a / `iphonesimulator27.0.internal`; the compiled test bundle reports 27A266a / `iphonesimulator27.0`. Both original metadata sets are retained.
- Runner source SHA256 `08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7` is unchanged from the phone session. All ten runner file bytes match. The source file API did not expose original runner POSIX modes; destination execute access was restored only on declared executable files before native signature validation.
- This was `test-without-building`, jobs 1, parallel testing disabled, on only device `A46DD32D-882E-459A-940A-8F403B43053D`, iOS 27.0 / 24A434. The original App, SDK and native driver were not rebuilt or modified.

## Locale and scope boundaries

Initial launch requested `en_US` / `(en)`. Cold launch requested `he_IL` / `(he)`. The original App chrome remained English; the existing 040 screenshot shows the Hebrew keyboard. Effective App localization was not independently queried. The unchanged original compiled resources contain no `he.lproj`; a requested launch locale does not establish full Hebrew App localization.

The external driver used public XCTest and only wrote command/result files in its own Documents container. Original UI actions used a fresh local-only QA account. Recovery-key display was skipped; actions 005 and 006 have both inspection and screenshots disabled, and the raw verification confirms no AX tree or image for those steps.

This packet leaves Pinkha full App acceptance, general text preservation, word-level anchors, IME composition, VoiceOver, Dynamic Type, multitasking and physical-device acceptance pending. It does not replace the original 22-method / 34-case gate or UI parity acceptance.

## Closed receipts and retention

The native job `job_022d05cd81a2` ran from 03:46:29.366389 to 03:59:32.217331 UTC. Its one XCTest case took 756.193 seconds. The log SHA256 is `addbd6c34847f2ca743973b486b666986dfb138eefcbb4c685202c86ac81359f`. The closed xcresult reports one passed case, no failed cases, and no skips.

The dedicated simulator was restored to light appearance and shut down at 04:00:26.985428 UTC. Only the owned simulator was changed; other workers and devices were preserved.

The complete raw ZIP, including the closed xcresult, is 19,584,202 bytes, SHA256 `cb281cb86974908065bdd0da8e7d2fe7c3ee21a759f96275604adad3aec5271c`. It contains 276 data entries plus its manifest (SHA256 `3ee9ed8fc8a52cbc9c3275d7713177d7e33cf79d93b11e7eb1a53b92f3fd2f50`). Every data/type/mode was verified after local restoration. No raw files were deleted. This is local plain-ZIP verification; there is no claim of successful encrypted remote archival.

All 47 native command/result JSON pairs and 18 selected original PNGs are committed here. The remaining native images and the complete xcresult remain in the sealed raw ZIP and original Mac2 evidence directory. `publication-provenance.json` binds each copied published file to its exact original ZIP member or preexisting local source. The previous phone packet's 113-file derivation is preserved separately without changing that packet.
