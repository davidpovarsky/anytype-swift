# UIKit UILabel attributed paragraph replacement probe

The genuine UIKit API probe passed on Mac1 with Xcode 27.0 (27A266a), iPhone 18 Pro Simulator running iOS 27.0 (24A434). The closed XCResult contains one selected method and one case, with two text fixtures inside the method, zero failures, zero skips and no runtime warnings. It ran from 2026-12-03 22:56:29 to 22:59:19 UTC.

This diagnosis answers one concrete review question in UI01 commit `d012ffcba9e0c9ba4701595b0693169de7a38d38`: after a label has been right aligned, does replacing its attributed text with a new left-aligned paragraph leave the alignment getter stale, causing the equality guard to skip correction?

## Observed result

For both English `Source` and Hebrew with niqqud `מָקוֹר`, assigning a fresh paragraph with `.left` resets both `UILabel.textAlignment` and the attributed paragraph to `.left`. The production helper's equality condition therefore requests a `.right` assignment. After that assignment, both values are `.right` and native rendering places the glyphs at the right edge. The getter is identical before and after drawing.

| Fixture after replacement | Getter / paragraph before guard | Ink margins before guard, left / right | Getter / paragraph after guard | Ink margins after guard, left / right |
| --- | --- | --- | --- | --- |
| `Source 2` | left / left | 1 / 129 px | right / right | 129 / 0 px |
| `מָקוֹר 2` | left / left | 1 / 149 px | right / right | 149 / 0 px |

The measured behavior resolves this equality-guard concern on the tested UIKit version. It does not require changing the reviewed UI01 source. Full stage observations, raw-file hashes, command, toolchain and device identity are in `receipt.json` and the exact event lines are in `test-events.log`.

## Scope and preservation

The probe uses Apple's actual `UILabel`, attributed paragraph implementation and text renderer in the genuine UIScene host previously qualified for the navigation component. The fixture uses system font18 and measures the alpha-ink bounds from `UILabel.drawText`; these raster measurements are API diagnostics, not application screenshots or visual acceptance evidence. No UIKit/model stubs or replacement editor exist in this probe.

Only `UILabelAttributedAlignmentProbeTests/attributedReplacementAfterRightAlignment()` was selected. The already passed original navigation three methods were not replayed. Product source and the original PropertyBlockNameAlignmentTests remain unchanged.

The original property-row target still must execute its two methods / three cases against the real PropertyBlockView, value renderer, fonts, Services and LayoutKit. Original App UI01 acceptance, iPad, other OS releases and physical-device acceptance are not established here.

The full raw XCResult, original source files, generated project, complete build/test log and exact command remain in `/Users/m1/builds/pinkha-final02-uilabel-alignment-probe-20261203` on Mac1. The owned simulator was already shut down after the test. Archive evidence is recorded separately in `archive-receipt.json`; originals have not been deleted.

The immutable local ZIP is 105,645 bytes with SHA256 `b0fb57d9151f5b735291016d613a60a7b0ad782386f66c4bbf250b8dbbd7c7fa`. Fresh local extraction verified all 64 records, modes, symlinks, extended attributes and the closed manifest bytes. Encrypted remote offload remains blocked: the initial helper invocation and one bounded continuation against the same object both returned Google Drive `RATE_LIMIT_EXCEEDED/defaultPerMinutePerProject`. No remote backup or remote restore is claimed, and no original evidence was removed.
