# Original Space file upload: source fix and native service controls

The candidate original service passed all nine component tests on iPhone17 / iOSSimulator27.2 at 2026-12-06 10:45:42 UTC. The unchanged original service passed the same corrected nine tests at 10:40:42 UTC. This is a native regression result, not a reproduced false-return defect or full document-picker acceptance.

Product source: `4ffa9942478b9d90a26afb75419b9cb278ac78f1`. Original baseline: `ebeff71ea9a574d305d27a096fe9bf5bd70125e5`. Both retain the current e22d qualified ancestry. Later documentation commits do not change the measured source.

## Product behavior

The original `uploadFiles` returned from the entire task-group body when any URL's `startAccessingSecurityScopedResource()` returned false, and did not balance successful acquisitions. The change attempts the original synchronous copy and metadata read for each URL. A false result grants no access; the original file operation still succeeds or throws its actual error. A successful acquisition is balanced in a defer after that synchronous work. The original independent FileData cache is then passed to the original asynchronous upload.

The only other production change is the original singleton factory line. It supplies the same original FileActionsServiceProtocol dependency through an initializer so the real service can be exercised at that existing protocol boundary. FileActionsService, its protocol/types, ImagePickerView, upload task registration/cancellation, photo/camera paths, Auth, SDK and engine producers are unchanged.

Parent source review of the full service and actual FileActionsService copy/metadata lifetime was CLEAR. Independent peer review of the initializer seam and fixture lifetime was CLEAR.

## What actually ran

The complete original AsyncTools package was compiled unchanged with its original AsyncAlgorithms and Collections revisions. The component consumed 13 genuine f34 dynamic frameworks and 16 declaration-module directories with the original same-toolchain restriction: Xcode27.2 / Swift6.4.2.1.9. There is no substitute Services/model/SDK or second AsyncTools implementation.

Each accepted phase rehashed 16 tracked source/configuration inputs, 863 dependency inputs and 116 selected original SDK inputs before and after execution. Only SpaceFileUploadService differs between the two measured source tuples. The source/configuration count includes the preserved ServicesDI factory line; that whole App file is not compiled by this component.

The tests cover real owned file copies and bytes, duplicate basenames and Unicode, empty and 64-item batches, actual missing-file errors, original protocol upload errors, retained original data after a partial batch failure, independent copied bytes while an upload awaits, and concurrent Spaces. The protocol double performs genuine isolated filesystem I/O and returns original typed models. Its return is not a real middleware acknowledgement.

Both full executed Products directories were copied and verified before any cache reuse. Each contains 107 regular runtime files: baseline264,038,645 bytes and candidate264,049,902 bytes. Each accepted packet has 1,074 members:1,055 regular files,18 source/declaration symlinks and manifest.json. The manifests preserve exact bytes and symlink targets.

## Retained outcomes

| Phase | Actual result | Interpretation |
|---|---|---|
| R1 | Resolver succeeded; controller error;0 tests | A Python variable collision was corrected. |
| R2 | Actual native build failed;0 tests | Genuine Pulse/PulseProxy/PulseUI declaration modules were missing; the same original SDK supplied them. |
| R3 | 6 passed,3 failed;6 assertions | The fixture incorrectly required a false access result. The real Simulator returned true. |
| R4 | No native dispatch | An added universal RAM-field requirement conflicted with canonical optional lease fields; the original measured resource policy was restored. |
| R5 | Resolver succeeded; no native dispatch | Available memory dropped below the unchanged real memory requirement. |
| R6 | 8 passed,1 failed;1 assertion | The fixture expected generic missing-file code4; original FileManager.copyItem returned read-missing-file code260. |
| R7 | Original baseline9 passed;0 failed/skipped | Corrected fixtures executed unchanged. |
| R8 | Candidate9 passed;0 failed/skipped | The same corrected fixtures executed against the minimal original-service fix. |

Every copy/error/content/batch assertion was preserved when the universal false premise was removed. The later R6 correction changes only NSFileNoSuchFileError to NSFileReadNoSuchFileError. Full failed results and binaries remain immutable. R2/R3 inherited descriptor wording is explicitly reconciled in native-r3-platform-observation.json; raw packets were not rewritten.

## Custody and limits

[native-component-receipt.json](native-component-receipt.json) binds the exact test nodes, source hashes, before/after equality, genuine graph, packet hashes and closure. [packet-index.json](packet-index.json) lists all eight retained native/controller phases. Every packet contains manifest.json. Complete raw logs and xcresults are in the phase directory inside each packet; actual binaries are under runtime-products/.

The borrowed root simulator7784B887-894C-4A96-A9E1-583059B6585C was returned Shutdown without erase/reset. All owned resolver/controller/native process groups were absent and all owned leases finished before sealing. No original producer, foreign cache, device or OS limit was changed.

The task remains open for the real false-return path, an externally granted document-picker URL and balanced access lifetime, current whole-App integration, physical device behavior and middleware upload acknowledgement. All measured synthetic access observations were true. The native controls therefore do not establish those missing outcomes, and no product-red, App, release or TestFlight claim is made.
