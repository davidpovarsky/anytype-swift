# Older native history and named-edition comparison — 2026-12-04

This is the preserved R1 result at source `20ea0892`. The later byte-identity
correction and its separate failing/passing regression are recorded in
[pinkha-history-pages-identity-r2-20261204.md](pinkha-history-pages-identity-r2-20261204.md).
The eight R1 tests did not exercise canonically equivalent, byte-distinct IDs.

## Published source

Implementation: `20ea0892e582b156b233c2cd4ab90ec41ff57d15`.

Base: `9022ff4972af5caeea0e90b620ebaa9522456671`.

Branch: `codex/pinkha-pro02-history-pages-20261204`.

The original HistoryVersionsService requests at most 300 revisions per page,
passes the native `lastVersionID` cursor, and sets `notIncludeVersion = true`.
Its unchanged source blob is `18501e74c9a7d095ea711fc933cd9f30af030d69`.
The original VersionHistoryViewModel already follows that paging contract.
Pinkha's edition wrapper previously requested only the first page.

The wrapper now offers **Load older revisions**, retaining accepted pages on
failure and allowing another attempt. It still calls the original history
service through the original native owner's read authorization. Empty,
duplicate, overlapping, stale, and nonprogressing pages are handled in a
transient display projection without creating a history store.

Comparison pickers include every existing named edition even before its native
page is loaded. Multiple names for one native revision are retained in one
choice with the original ID. A bookmark's creation time is never presented as
the native revision timestamp. Selected older rows retain their real known
timestamps during toolbar refresh.

The controller suffix beginning with `nameCurrentEdition` is byte-identical to
the base, including naming, comparison, durable-current verification, restore
preparation, recovery bookmarks, confirmed restoration, and native read helpers.
Its SHA-256 is
`852f9502aede3bba59235142cab28e96bda80d7c0a75dba7cf98816345c6dbbc`.
No native checkpoint producer, metadata writer, service implementation, SDK,
package pin, or native mutation authority changed.

## Exact changed inputs

| File | SHA-256 |
| --- | --- |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionHistoryPage.swift` | `9746cf2a3799cdfd923bba5aab0a27dcbc2b5ab6dea6f974c13c3354177da1da` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionHistoryPageTests.swift` | `092676e1af60fd93b39bca268799f25a0829edf9473493837c0c3e15f1d80d3c` |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaNativeRevisionController.swift` | `dddb6599238cdbceae5a58b4912198006c828462a73d4bf55383b03ea4fbc764` |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift` | `ef344deaaf0ef2468bded60a11a4cb09936674dda5735a38f97fab2b6f3a4501` |

## Native component result

The exact published commit was checked out into an isolated sparse source
workspace using ordinary Git. The **full original PinkhaKit package at that
commit** was compiled with its unchanged manifest, original dependencies, and
isolated owned caches. This run did not use an older grafted package graph.

Completed **2026-12-04 15:05:50 UTC**, using Xcode 27.2 and Apple Swift 6.4.2
on macOS arm64.

Command: `swift test --jobs 1 --filter PinkhaRevisionHistoryPageTests`, with
the explicit original package, scratch, and cache paths retained privately.

**8 tests passed, 0 failures.** Build: 48.92 seconds. Selected tests: 0.006 seconds.

The new production projection tests cover:

- Native order, original timestamps, and duplicate IDs in the first page.
- Extending 300 native rows with overlapping older rows and stable selection.
- Empty and entirely repeated pages retaining accepted history.
- A page returning to an accepted cursor without causing a loading loop.
- Invalid-page errors retaining accepted rows and the cursor for retry.
- A stale cursor response after refresh leaving the new page unchanged.
- All 256 bookmark records remaining represented, including multiple names for
  one revision, without invented native dates.
- An older selected revision retaining its real date across refresh and
  rejoining loaded pages without duplication.

All **177 input files** remained unchanged. The original TorahInspectorKit
dependency was exactly `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, clean.
The source checkout had no tracked changes. Previously accepted test methods
were not selected for another run.

The two exact original App files passed `swiftc -frontend -parse` separately.
That establishes syntax only.

## Evidence integrity

| Evidence | SHA-256 |
| --- | --- |
| Input manifest | `05d6432b95bd0e4108959d60e40d99b865f2a0095f2b4d4495885ff8d9c76001` |
| Native receipt | `79ef328d51d445d3ec9b5c2233bfdcafadc10fe5c793756fa62703bc0bdae2d3` |
| Native test log | `fbf984709a3dbaf85c89ff4ef8980b1159311b6005d46536780ca004e38bf319` |
| Empty App syntax log | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Source-binding receipt | `c87fc6172751729cf53d1a72678597df9216a0a12eebd9ba1b02972618309bf4` |
| Private five-file evidence archive | `171a34c4bcc2aeccf9d877cc8a6bade64e75530fac099f8b20d9bf559d5b270f` |

The private evidence was copied to the development server and read back with
matching hashes. The qualification Mac retains its exact source and evidence.
The base controller's preserved suffix was independently checked on the
development server against the native source-binding receipt.

## Remaining acceptance

This qualifies the display projection, not a live native history session or the
complete original App. Original-App type checking, actual paging and error
recovery with real native records, iPhone/iPad/VoiceOver, selection and navigation,
save/reopen/restore/Undo, permissions, and checkpoint creation remain separately
owned product gates. The broad editions task remains open.
