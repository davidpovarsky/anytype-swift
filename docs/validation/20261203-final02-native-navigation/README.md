# Original native navigation: actual component acceptance

**Three original navigation test methods / three cases passed on real UIKit in iPhone 18 Pro Simulator, iOS 27.0 (24A434).** Xcode 27.0 (27A266a) returned 0. The closed XCResult independently reports 3 passed, 0 failed, 0 skipped and 0 expected failures.

The source is `302960f9148519905f2a26315d5ace87fc298e08`. Authenticated file reads verify that all four original navigation/test/diagnostic source blobs remain identical in canonical shared main `9f953bbc4245c8d8faec4c0b7fd54d00d9ff5c5c`. This permits reuse of this component evidence for those unchanged inputs without another test run.

## What ran

- `applicationDirectionPreservesOriginalRecognizers()`: actual public UIKit recognizer identity, native delegates and enabled state survive app-direction changes and repeated observer setup.
- `liveStackAndDirectionDecideEligibility()`: actual hidden-bar UINavigationController push/pop lifecycle retains the native recognizers and delegates.
- `progressFollowsEffectiveDirection()`: the existing normalized-progress helper produces the original expected result in both effective app directions.

The complete production controller and bridge and the exact committed test file were compiled. The test-only scene host uses UIApplicationSceneManifest, UIWindowSceneDelegate and UIWindow(windowScene:). The passive navigation diagnostics were assembled from exact original declarations; their full source, UTF-16/line boundaries and compiled hash are recorded in `source-closure.json`. No test body or assertion changed between source publication and this run. No alternative editor, fake UIKit or synthetic gesture implementation was used.

The hidden-bar component check is direct stack/ownership coverage. Touch-driven content/edge cancellation and completion, the actual recognizer pan subclass/progress callbacks, original App/UI4, RTL text/Properties, accessibility and physical devices remain independent gates. The unchanged original `testAppWideDirectionPersistenceAndInteractiveBack` still owns that actual application journey.

## Retained failures and sequential reroute

Mac2 R1 compiled but its original isolated host did not adopt the scene lifecycle required by SDK27.2. It failed before tests. After preserving the failure, only the host gained the public scene lifecycle. Mac2 R2 compiled and linked again, then exited 65 before test methods because CoreSimulator failed to prepare the owned device with “Invalid connectionUUID specified”. These failures remain in their original raw logs and result bundles.

A live Mac1 check found the simulator service responsive. R3 used a new dedicated device, separate DerivedData, Xcode27.0, two build/compiler jobs and the unchanged production/test/scene-host bytes. No simultaneous duplicate navigation test or shared simulator/service restart occurred. The three Swift Testing cases actually executed; the earlier XCTest “0 tests” bootstrap line is not the counted result. `test-events.log` preserves the complete actual event excerpt.

## Raw evidence and archive

`acceptance.json` contains the exact command, source hashes, toolchain, device identity, three named outcomes and raw result/log hashes. Its raw-XCResult fingerprint is explicitly a canonical file-inventory digest, not a claim that a directory has a single native file hash.

Both immutable encrypted archive objects completed the existing helper's verified offload and a fresh restore. File bytes, modes, symlink targets and extended attributes matched (72 Mac1 records and 1,464 Mac2 records); every local original remains. The Mac1 helper's original bounded retry recovered from a Google Drive per-minute quota error. Full receipts preserve that event in `archive-receipts.json`; no duplicate upload or account change was used.

The archives contain the original source snapshots, project/scene host, raw logs, result JSON, whole XCResults and the closed evidence inventory. The compact publication packet was derived afterward from those unchanged raw inputs. `source-closure.json` and the two small host files below make the scene-host preparation reviewable without changing product code.

- [Acceptance and exact identities](acceptance.json)
- [Original declaration/source closure](source-closure.json)
- [Actual test events](test-events.log)
- [Complete archive helper receipts](archive-receipts.json)
