# History paging byte identity — R2, 2026-12-04

## Reviewed correction

Successor source: `49ec5c360dff0a91dd905cc455944198885eaf89`.

Parent: `20ea0892e582b156b233c2cd4ab90ec41ff57d15`.

Branch: `codex/pinkha-pro02-history-pages-20261204`.

Independent review found that the new paging projection used Swift String
equality for opaque revision IDs. Canonically equivalent strings can contain
different UTF-8 bytes, so its sets, dictionaries, cursor checks, and selection
retention could coalesce distinct supplied values.

The projection now uses `Data(id.utf8)` keys consistently, preserves the original
ID strings, compares row and choice values byte-exactly, and exposes byte keys
for SwiftUI rows and picker tags. The picker returns the original selected
string to the existing caller. No ID is normalized or rewritten.

The original typed AnyNativeHistoryReader retains its ASCII grammar. The App's
existing HistoryVersionsService directly returns protobuf rows and does not call
that typed validator. This correction preserves values at the display boundary;
it does **not** assert that any native backend accepts Unicode revision IDs.
Existing native validation, authority, comparison, and restoration remain
unchanged.

## Exact successor inputs

| File | SHA-256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionHistoryPage.swift` | `fef2db13185c4604706be7494aaee886e93d6848f95deafffdc79ea59c83eb4d` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionHistoryPageTests.swift` | `b7faff487b6b6269be2eea2cc54eac6e72339a1a01b81b6f4820152241ee867b` |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift` | `1cc6308b4bb7560bc6cfc379b1f51f5748204669ef2e7922ccee3457ba664fe1` |

The native controller is unchanged from R1. Its complete naming/comparison/
restore/durable-current suffix still has SHA-256
`852f9502aede3bba59235142cab28e96bda80d7c0a75dba7cf98816345c6dbbc`.

## One meaningful native regression

Added method:
`PinkhaRevisionHistoryPageTests.testDistinctIDBytesRemainSeparateInPagesCursorsNamesAndSelections`.

The same test source was used before and after the correction. It checks row
identity, distinct page entries, cursor matching, independent bookmark names and
timestamps, selected-row retention, and subsequent paging using two different
UTF-8 representations. It checks the display projection only.

**Baseline:** original production source `20ea0892` plus that one added test.
Completed **2026-12-04 15:17:42 UTC**: **1 method, 12 assertion failures**,
actual Swift test exit 1. The failures and exact baseline inputs are retained.

**Corrected run:** the full original PinkhaKit package checked out at published
`49ec5c36`, with the same test bytes. Completed
**2026-12-04 15:20:48 UTC**: **1 method passed, 0 failures**, exit 0.
Build: 14.09 seconds. Selected test: 0.003 seconds.

Both runs used the existing isolated owned cache and Xcode 27.2 / Swift 6.4.2.
All 177 recorded inputs remained unchanged within each run. The green source
checkout had no tracked changes, and original TorahInspectorKit dependency
`fc4b0aca347e6ad9f9172231b3f06d0fba184fea` remained clean.

The eight R1 methods are byte-identical and were not selected again. Their
earlier eight-method result remains bound to R1; this is not a newly executed
combined nine-method suite. The two App files passed syntax parsing on the
successor; no App type checking or mounted UI acceptance is claimed.

## Preserved evidence

| Evidence | SHA-256 |
| --- | --- |
| Baseline input manifest | `2f99755bdb5af693ccfaf29d712e488e3d229e5355171a31b121a40cd8613d48` |
| Baseline receipt | `a967bf7444f955b3230f0fdeafc4b973f6b59d288466e30dc6624692b5fc67f0` |
| Baseline failure log | `292df963a3f46fc174ff208993e629e631c8a492678378a693913a0b89d068e1` |
| Successor input manifest | `aa373ab2ad821a978f2cfc1e87400b0579cf26beba35b06bda878363078f9cc3` |
| Successor receipt | `5e551ee0dfcfbd9f75a1db3ba43dca4e9f74335708fa3a4b0e317273bbf83fec` |
| Successor test log | `b400a6c05c31f0e3d87f68d946ea18bde80c2444e368e9ed2ba4693cd06fcfbe` |
| Source-binding receipt | `fc5f5fb2edabf83047834053086d7010ca3cde1a87deebac6afd9fe706dbb49e` |
| Private eight-file R2 evidence archive | `ceff8f7551ab5b72c8ebb2c8add62da6d188c87cc53e4e754e7f4b60f9e49345` |

Raw evidence is private. The exact source, failure, corrected result, and byte
binding remain separately identifiable. Full native/App history, permissions,
restore/Undo, physical-device and release acceptance remain open.
