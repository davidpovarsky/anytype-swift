# Comparison pane recovery — component qualification

## Outcome and source

A failed source no longer removes the other source from the comparison. Each
pane owns its loading/error state and retry action. The existing Inspector
repository still owns all document reads, request coalescing and caching.

- Source commit: `d10cf8118a6332ee68baafd3cbb38508059a7b4e`
- Base: `5402503c9806d27212597aca3fde628b77be2f5c`
- Branch: `codex/pinkha-pro02-comparison-panes-20261204`
- Original TorahInspectorKit dependency: `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`
- Dependency checkout was clean at readback. The package manifest and dependency
  pin were not changed.

The product change consists of the new `PinkhaSourceComparisonPane` presentation
model and its use by the existing `PinkhaSourceComparisonView`. Each adaptive
pane receives only its own retry generation. Both tasks remain outside the
adaptive layout, and the successful counterpart retains its document and scroll
binding while another pane loads or retries.

Generation checks reject late success and failure after a source changes.
Cancellation/dismissal fences presentation without cancelling the original
shared repository request. Captured excerpts use the original stored document;
a display title never becomes an edition identifier. Reader navigation checks
the currently selected pane and uses the original `readingSelection`.

## Executed qualification

The original PinkhaKit Swift package compiled and the six new XCTest methods ran
on macOS arm64 using Xcode 27.2 (27B52), Swift 6.4.2
(swiftlang-6.4.2.1.9). The run finished at 2026-12-04 13:55:55 UTC.

The provider replies in these tests are controlled fixtures supplied to the
original `TorahInspectorRepository`. They exercise the production pane model and
repository behavior; they are not live provider, mounted app or device tests.

| XCTest method | Observed result |
| --- | --- |
| `testOneFailedPaneRetainsOtherSourceAndRetriesOnlyFailure` | PASS; valid counterpart retained throughout retry; provider call counts 1 and 2 |
| `testSupersededSuccessCannotReplaceCurrentSource` | PASS; late old document cannot replace the current selection |
| `testSupersededFailureCannotEndCurrentLoadingOrShowOldError` | PASS; old failure cannot clear the new loading state or publish an error |
| `testCancellingOnePaneDoesNotCancelOriginalSharedRead` | PASS; cancelled pane stays empty/error-free, second pane succeeds, one provider call |
| `testLeavingOrClearingPaneRejectsPendingPresentation` | PASS; leaving/clearing the pane rejects pending document publication |
| `testCapturedEditionsAndLegacyExcerptDisplayWithoutReplacementFetch` | PASS; exact captured editions and legacy text remain visible; zero replacement fetches; legacy exact navigation still fails honestly |

Result: **6 tests executed, 0 failures**, XCTest duration 0.010 seconds.
Package compilation completed in 49.08 seconds. Only this new test class was
executed; unchanged acceptance suites were not rerun.

A separate `swiftc -frontend -parse` invocation on the original comparison view
returned exit 0 with an empty diagnostic log. This establishes syntax only.

Commands, shown relative to the isolated qualification workspace:

```sh
DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer \
xcrun swift test \
  --package-path source/Modules/PinkhaKit \
  --scratch-path .build \
  --cache-path .package-cache \
  --jobs 1 \
  --filter PinkhaSourceComparisonPaneTests

DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer \
xcrun swiftc -frontend -parse \
  source/Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift
```

## Source binding and private evidence

The source archive contained 168 files, verified before and after execution.
The three changed files had these SHA256 digests:

| File | SHA256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonPane.swift` | `c7505b0cdf5353903a1b56f2da3e1168fb7132cf75acb9d89ad84f57b77a5d2c` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonPaneTests.swift` | `210202f89ab3f83779da2360b2aab8580a566bb0890c794a264f6a6b073e266d` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift` | `98ed828b6ecc5ed0865a2d17539d46b8018f236bd2278cdaea1570c40aa1ce29` |

Evidence identities:

- Source archive: `b236be87c411fb5a824dac765d9883e2862e35bf8b1ca245bab05d1cf3980da2` (337,747 bytes).
- Input manifest: `fd23e803234189c40059958a81f04ac337dacd8ae1a844a715045f6f4acaaf91`.
- Native result receipt: `31d10ff38e1f48450fd7a9a7bd7026e9f7137c2ea654524929e5295308b8dbee`.
- Native log: `79d3f40cb3b3c74ac2d9d025e646844ad2f03be0f5747930c0595c1acebfe838`.

The complete receipts/logs are retained privately with verified readback on
the development server and Apple runner. This public record contains only
sanitized qualification metadata.

## Remaining acceptance

The broad two-column research task remains open. This component qualification
does not establish current-app typechecking, mounted retry interactions,
iPhone/iPad layout, rotation, VoiceOver, physical hardware acceptance or
TestFlight readiness. Those gates require the existing original app/native
owner and its actual product evidence. No SDK, Journal, storage writer, T7
provider authority, dependency pin or release ownership changed.

Rollback is a normal revert of source commit `d10cf8118a6332ee68baafd3cbb38508059a7b4e`.
No persistence or schema migration is involved.
