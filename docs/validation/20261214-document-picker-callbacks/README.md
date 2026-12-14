# Original DocumentPicker cancellation callbacks

## Source and behavior

Base: Pinkha PR 8 at `d1ead333d19a2112133741fc80a56bdfc6f16f5c`.
The only product source changed is
`Anytype/Sources/FrameworkExtensions/SwiftUI/DocumentPicker.swift`.
Its original blob `b3dbdaf6e5029722b49a58469c99f511799399c8` is also present
unchanged at upstream `anyproto/anytype-swift` develop
`0279aeecd250132be946f815311cc5dad3a794f6`.

The original SwiftUI wrapper exposed selection only. Native delegate
cancellation had no callback, an empty selection returned without a terminal
notification, and repeated delegate callbacks could deliver selection again.
The existing Native UI inventory at `160582d3` already identified this
cancellation seam; this change implements that bounded source prerequisite.

The original view now accepts a default no-op `onCancel` callback before the
final `onSelect` argument. Existing trailing-closure callers keep their original
meaning. The original coordinator marks itself finished before invoking a
selection or cancellation callback, so repeated or reentrant events cannot
deliver a second result. Empty selection is cancellation. The existing
single-selection controller configuration and first-URL behavior are retained.
A new coordinator has independent terminal state.

The three callers were read at the exact base: InternalDebug/DebugMenuView,
PublicDebug/PublicDebugMenuView, and ServerDocumentPickerView. They are unchanged.
This is a generic correction to the original component, not a copied picker,
parallel renderer or Hanlin runtime. It changes no SDK 58 pin, credential path,
build candidate or release inputs. The owner authorized development directly;
the scoped source notice to the Pinkha integration mailbox is Asana
`1221451032234333` under mailbox `1221440589238176`.

## Executed focused checks

On Mac 2 at 2026-12-14 00:47–00:48 UTC, the entire exact product source was
concatenated with `Scripts/validation/document_picker_callbacks.swift` into
one compilation unit so the fixture could exercise the original fileprivate
coordinator. No source declarations were substituted and no UIKit/SwiftUI
stubs were used.

- Apple Swift 6.4, language mode 6, iPhoneSimulator 27.0 SDK, target
  `arm64-apple-ios18.0-simulator`, one compilation job: **exit 0**, 24.650 s.
- The resulting executable ran on an already booted iPad Air M3 simulator,
  iOS 27.2, device `B47F46C2-E3E4-4012-B998-34BC27FDBAFC`:
  **exit 0**, 1.804 s, **7 scenarios / 15 assertions passed**.
- Scenarios cover initializer compatibility; success and multiple returned
  URLs; late/duplicate callbacks; explicit cancellation; empty selection;
  a fresh coordinator after termination; and reentrant selection/cancellation.
- No app was installed, opened or closed, no window was presented, and no UI
  automation, simulator boot, shutdown or erase was performed.

`RESULT.json` contains exact argv and input hashes. `runtime.log` is the actual
JSON result; the successful `compile.log` is empty. `SENTINEL_RESULT.json`
retains the original job `job_8b0e3855b42e` response, including its completion at
00:48:38 UTC. `controller.py` is the actual bounded execution controller and
input capture. Its fixed original output directory already exists; use a new
private destination when deliberately reproducing the run, not an overwrite.

The process-group memory samples in that receipt are observed samples of the
named group, not a claimed peak for all simulator services or the whole host.
`POST_RETURN.json` confirms no remaining process referencing this workspace or
executable at 00:51:36 UTC. The preserved workspace occupied 51,083,541 bytes.

Product source SHA-256:
`6f4072f7919329524fbbad701ac3f09ed404c75813b3545676362ed6735d47f4`.
Fixture SHA-256:
`4a99e5658b405a6d9873926e3079173e87340e6ea688ddfd82026dfe7561bdca`.

Elad independently reviewed these exact two source hashes, the original blob,
the three original callers and the terminal/reentrant behavior. He reported
no open source finding and did not repeat the tests. Publication readback and
the final anchored review are recorded in the PR discussion.

## Remaining boundaries

These checks directly invoke the real UIKit delegate methods. They do not
prove visible file selection, file-provider behavior, security-scoped URL
handling, original app acceptance or a live Hanlin call.

The change handles `UIDocumentPickerDelegate` success, cancellation and empty
selection. Programmatic teardown, interactive dismissal of the containing
SwiftUI sheet, and reuse of the same coordinator/controller across distinct
presentations are not accepted by this receipt. A future native-call adapter
must bind those original presentation-owner boundaries explicitly and retain
the original request's scene/account, cancellation, deadline and once-only
result authority. SDK repinning and same-call integration remain separate.

Native UI mounting, full Pinkha build, consumer roundtrip, accessibility,
physical device and release acceptance remain **NOT_RUN** for this change.
