# Official Anytype native iPhone reference — 2026-12-04

## Result and scope

The unchanged official `anyproto/anytype-swift` source at **7f4faf14b1d14274564a182c223d408527ce028f** built and ran on a real iOS Simulator runtime. This packet contains native XCTest actions, accessibility snapshots and original PNG screenshots of its Home, editor and Properties UI. It is a runtime reference for Pinkha; it does **not** qualify Pinkha's current App, UI parity, storage or complete editor acceptance.

The observed Hebrew body input was shortened. The same exact input entered through the original Properties text field under the same **en_US / light** conditions was preserved in its native accessibility label. The cause of the body discrepancy remains unresolved. Neither the screen images nor this control establish whether product callbacks or automation timing caused it.

The original source remained tracked-clean at closure. There was no alternative editor, generated screen, disabled product feature, middleware producer, release upload or original App source change.

## Exact input and observations

The existing external driver uses the public XCTest operation:

```swift
case "typeFocused":
    app.typeText(try XCTUnwrap(command.text))
```

After creating an original Page, the driver entered its title, sent Return, and entered this string into the newly focused body block:

> שָׁלוֹם עולם 👩🏽‍💻 — בדיקת עברית

Its UTF-8 SHA-256 is `d920d5c448a61a8025173d6a72e8f4a5b1cff6c0546cd127bcb6ff50f673bab6`. The [exact comparison receipt](native-input-comparison.json) retains all Unicode scalars and the original delivered control command.

| Native route | Actual observation |
| --- | --- |
| Fresh body input, English request and light appearance | Original editor displayed a shortened beginning. |
| Original block Select All → Copy → original Properties Paste → cold reopen | The full native AX property label contained `שָׁלולם 👩🏽‍💻 — בדיקת עברית\nEnglish block 123 — native editor.\n`. This confirms the shortened value persisted through that route. |
| Original Properties field, Hebrew request / dark | Exact full submitted input was present in the native AX property label. |
| Original Properties field, English request / light | Exact full submitted input was present again, matching every UTF-8 byte and all 31 Unicode scalars. The image also shows English keyboard and light original sheet. |

One public `simctl pbpaste` returned **-11 and zero bytes**. No clipboard-read success is claimed. The exact copied value above comes from the original visible Properties accessibility label.

R2 command records were recovered from exact retained Sentinel execution arguments. Its old runner container was replaced by the next XCTest session; the packet does not mislabel those recovered command records as copies of the removed container files. R3 delivered command files were copied directly from its runner container before further work.

## Actual native reference journey

The retained native observations show the original Channels Home and My First Space, creation of a Page, title and separate Hebrew/English body blocks, native block selection and Copy, and the original Properties Sheet. A Text property named `Reference Note ` was created through the original Add property picker. Its trailing space came from an observed stale coordinate action and remains recorded rather than being silently corrected.

The original Page and property value were reopened after a cold relaunch. The same installed App was captured in light and dark appearance. A bullet style was selected using the original Style panel; Return produced a new empty bullet, subsequent Backspace actions changed and removed that empty block, and original Undo/Redo actions were followed by settled accessibility snapshots. Background/foreground navigation was also observed.

The matrix is deliberately bounded. Dragging in this journey included original sheet dismissal; it is not drag/drop content acceptance. AX snapshots do not constitute a VoiceOver interaction test, and XCTest `typeText` does not constitute IME composition acceptance.

## Source, native input and toolchain

- Official source: `anyproto/anytype-swift@7f4faf14b1d14274564a182c223d408527ce028f`, tree `2f4820e7fe82f7b4605dbb2458b61e1027d7bbe3`.
- Official Heart release **464226219**, asset **815533576**, `ios_framework_v0.51.14-nightly.20261201.1.tar.gz`.
- Published native archive: **175,712,715 bytes**, SHA-256 `81666bf58f2a1f0e657b3cc60210b215d99cf67211ea1a62f2c2ebdafd98b745`; exact published archive verified and staged.
- Xcode **27.0 / 27A266a**, iOS Simulator **27.0 / 24A434**, owned iPhone 17 Pro **E925ADC8-4E5F-498E-8DD8-6981C3BFC21C**.
- Original bundle: `io.anytype.app.dev`, App version `0.49.0`, build `0`.
- Original App build job `job_f5035b7a7b3e` exited **0**, with unchanged tracked source and original package lock. Simulator ad-hoc signing overrides are recorded in the original build receipt; no physical-device signing or capability acceptance is implied.
- External driver SHA-256: `08c06c9105be1941d54eae7edf96c7c5feeeeed52a1423ad9f4e78da501efed7`.

The historical UI audit used original source **d857b23e…**. This runtime reference uses the newer official **7f4faf14…**; their version distinction is explicit and the old audit evidence is not relabeled.

## Locale precision

Each observation retains the **requested** `-AppleLanguages` and `-AppleLocale` arguments. The original App's chrome remained English under both requests. Its previously collected exact bundle inventory contains 17 top-level localization folders and 25 in `Loc_Loc.bundle`; neither contains `he.lproj`. The keyboard was observed in Hebrew under the Hebrew request and in English for the final English control.

The packet does not claim effective Hebrew App localization or infer a locale-setting defect merely from the launch arguments.

## Retained failures and execution results

The external native command session is an automation carrier, not a product test suite. Its final continuation passed **one XCTest test with zero failures** after nine inspected actions and an explicit finish. This qualifies that bounded execution only.

Earlier failures remain intact:

1. R1 and R2 exact-label Home control lookups found an element but failed their unchanged `isHittable` assertion. Their raw logs and terminal status remain; none are converted to PASS. The existing coordinate action subsequently opened the original Home search.
2. An earlier external-driver build used unavailable `NSStringFromCGRect` and failed. Its source is retained under `driver/FailedR1`; the current driver uses the documented `NSCoder.string(for:)`.
3. The R1 failed test's log finalization remained blocked. Only its verified owned xcodebuild received recorded INT/TERM; its terminal code was **-15**. R2 closed naturally with **65**. R3 closed naturally with **0**.
4. A Sentinel shell-spawn request returned **Errno 35** before the R3 Clear command reached pending/delivered/results. Documented non-spawning file upload then delivered that same existing public-XCTest command, followed by the same input and finish. The App, driver, assertions and services were unchanged.
5. Native screenshots and results preserve stale-coordinate actions and their actual effects. An action's name is not treated as proof of its intended effect.

## Resource and archive custody

At phone closure, a fresh Mac1 preflight found a peer Lorvex native iPad lane. No new stock iPad was admitted. The owned stock iPhone was already **Shutdown** at handback; its shutdown request returned native **405 / process 149** and was retained as a no-op, not a successful transition.

At this packet's seal, iPad, physical-device, multitasking, complete interactive-back, VoiceOver, IME composition, Dynamic Type and Pinkha App parity remain **NOT_RUN**. A possible Mac2 iPad reuse requires an independently free native slot and verified transfer of these existing artifacts; this packet does not anticipate its result.

The complete closed-phone evidence ZIP is retained on Mac1 and was downloaded and verified locally:

- `stock-phone-closed-evidence.zip`: **11,645,992 bytes**, SHA-256 `267f57adda8e37464e4ba08535f5505a603e25445cd9104d919828af9390206a`.
- **154 entries** were checked byte-for-byte against the retained manifest.
- This Git packet retains raw JSON/command/log evidence, the current and failed driver source, and selected unchanged native PNGs. The complete archive also retains the other captured PNGs.

The approved encrypted archive helper failed with Google Drive **403 RATE_LIMIT_EXCEEDED** for the public App ZIP and one bounded same-object continuation. Both failures and all original local artifacts remain. There is no claim of remote encrypted backup, successful restore or cleanup.

