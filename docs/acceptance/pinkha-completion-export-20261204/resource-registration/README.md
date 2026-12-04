# Original PinkhaKit resource registration correction

This successor corrects a source integration defect found during root review of commit `97f96e6a774b4e1714d954f83a29c3045c0dc564`. The original package manifest admitted only `Tests/PinkhaKitTests/Torah/Fixtures`; the five new formatter JSON fixtures in `Authoring/Fixtures` were therefore absent from its test resource graph. The earlier focused native harness admission did not establish admission in the original package.

## Change and ownership

Only the existing `PinkhaKitTests` resource list changes, adding `.process("Authoring/Fixtures")`. All dependencies, source declarations, platforms, compiler settings, and the exact TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` pin remain unchanged. The five JSON fixture bytes, original tests and assertions, and production formatter/exporter source are unchanged.

Manifest before: Git blob `39f794e7afc4e4802c0d571d24e82e6f6825681c`, SHA256 `01e6c644312899b424102ec26cc6f8efb0eeb24a51f102928dc105c179641b6d`.
Manifest after: Git blob `17e64253dcb65f8f231f565511424edc6c2785ae`, SHA256 `66ec6f52a4b31f7666807fb5ecf6c69ab7d12ef5be7d678371377c88ac30d123`.

Fresh ownership checks on 2026-12-04: canonical Heartbeat sessions sorted by report time at04:19:38UTC; current Asana IDEA04, root journal and original producer intake; actual FINAL02 Mac source at04:19:00UTC (tracked-clean manifest39f794e7); original FINAL04 Google source trees at04:18:58UTC (clean, no matching active source processes). Current shared350e6c7d had the same manifest. Root confirmed no known current lease on this exact manifest. Existing active editor, producer/default-pin, Journal, T7 and shared provenance-map ownership was preserved.

## Actual original-package verification

The complete original `Modules/PinkhaKit` tree from97f was archived without rewriting it:163 files, input archive SHA256 `4605b8e173f5086747a30aef32206d464a419ec747a505c603f01466123b7e8c`. A separate Mac2 path and scratch directory were used:

`/Users/m1/builds/pinkha-completion-export-f3d749a0/package-resource-admission/`

Four commands ran once: original `swift-package dump-package` and `describe --type json`, before and after the manifest edit. All four exited0; their exact argv, elapsed times and raw stdout/stderr hashes are retained in `commands.json` and the corresponding files. The selected explicit toolchain is `/Applications/Xcode_27.2.app/Contents/Developer`; later direct version readback confirms Xcode27.2/build27B52 and Apple Swift6.4.2 (swiftlang-6.4.2.1.9, clang-2100.4.1.1).

Actual SwiftPM resource discovery changed from16 to21 resources. The exact five added paths are the formatter JSON fixtures. Every prior resource remains admitted, including both original PDF fixtures. A semantic comparison of the compiled manifest JSON, after restoring its prior resource list, is exactly equal to the baseline JSON. All162 other package source/resource files remain byte-identical.

### Retained verification failure and inventory correction

Native job `job_b41d46f1a34d` exited1 **after all four SwiftPM commands succeeded**: its bookkeeping incorrectly expected seven files inside `Authoring/Fixtures`. The actual original source has five JSON files there; the two existing PDF fixtures already live in `Torah/Fixtures` and were already admitted. The original script and job failure are retained in `original-admission-run.py` and `original-job-result.json`.

The follow-up `resource-admission-check.py` only reads the already-saved command outputs and current source hashes. It verifies five newly admitted JSON files plus the two separately located preserved PDFs, exact resource-set difference, unchanged manifest semantics outside resources, and unchanged source. **No SwiftPM command, product test or prior passing native test was replayed.** Its result is `resource-admission-receipt.json`, SHA256 `c17a9fd3694be9bcd60b48ccb0122ff34447f2bb4cf0c1ffbda00a04da655588`.

A SentinelX internal error occurred before any follow-up output file existed; exact file-presence inspection confirmed that absence. The authorized existing strict SSH route completed the saved-output verification. No authentication or host configuration was changed.

## Scope and remaining gates

This proves admission by the actual original package manifest/resource discovery. It is not an additional product compilation, test-suite pass, App typecheck, device or release result. The previously retained formatter and actual native DOCX/PDF results remain qualified by their exact source hashes. The original PDFKit mixed Latin/numeric copy failure and all30 original assertions remain unchanged and open.

The previously queued existing CI run47264513004 was not successfully cancelled: the connector has no cancellation operation and the available CLI has no authenticated session. No credentials were initialized and no manual workflow was dispatched. Successor source publication is a materially changed resource registration; report its automatic CI status separately when observed.
