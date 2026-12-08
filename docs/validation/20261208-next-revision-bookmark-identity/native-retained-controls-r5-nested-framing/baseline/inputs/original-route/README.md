# Exact native revision text comparison — 2026-12-04

Task: [1221157205901761](https://app.asana.com/0/0/1221157205901761). Parent IDEA07: 1219878944126484. Root journal: 1221170360846664.

## Implemented behavior

The original `PinkhaRevisionComparison.changes` now compares the UTF-8 bytes of two present native text values. Canonically equivalent Swift strings with different original bytes are reported as a text change. Absent text remains distinct from present empty text, and original addition/removal ordering and relative block-move detection are preserved.

The actual original `PinkhaNativeRevisionController.compare(previous:current:)` calls this helper after its existing owner-fenced native history reads. Its `orderedText` function copies `text.text` directly from native blocks. Controller Git blob: `7a1a8aaa9e449d6ce1ddf8c134ff1dface0e5d14`; it was read only and remains unchanged. This is the existing display comparison path, not a new history provider or store.

The correction changes only the equality guard in `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionBookmarks.swift`. The complete source prefix before `PinkhaRevisionComparison` is byte-identical to the previously integrated bookmark capacity fix, including metadata/schema handling, the 262,144-byte prewrite budget, CAS, naming, merge/remove and readback. Native IDs, original snapshot text and the before/after values are retained as supplied. No normalization is performed.

## Reproduced original failure and exact final verification

Both executions used the same two new methods in the existing `PinkhaRevisionBookmarksTests.swift`, the same package admission, the same original metadata-store protocol, and the same native toolchain.

| Native execution | Original comparison source | Result |
| --- | --- | --- |
| Baseline, 06:24:27–06:24:53 UTC | `f7a0d934d0ee099c9eaaf021fa50f792bf52901c` | Two methods executed; exactly three assertion failures; exit 1 |
| Final, 06:26:28–06:26:31 UTC | `d7b34f9e33334312b29e9bd8579b0886e99dc9cc` | Same two methods passed; zero failures; exit 0 |

The failing method demonstrates three distinct retained-byte cases:
- Hebrew presentation form U+FB2A versus U+05E9 U+05C1.
- Hebrew shin/dot/qamats with different combining-scalar order.
- Composed Latin acute accent versus decomposed base-plus-mark.

For every case, the test first proves that Swift String equality considers the strings equivalent while their UTF-8 bytes differ. The original helper returns zero changes and fails the expected one-change assertion. The corrected helper returns the change with exact before/after bytes, the original block ID and no false movement. A byte-identical comparison remains empty.

The second new method passed in the original baseline and again after the correction. It separately verifies present empty text versus absent text, addition and removal, native output order, simultaneous movement plus a Unicode byte change, movement with unchanged Hebrew/emoji text, and an unchanged empty block. This protects those semantics from a nil/empty regression in the new equality guard.

All **ten previously accepted methods** and their helpers remain byte-identical and were not selected or replayed. The existing seven original acceptance cases and the sibling's three bookmark-capacity cases are retained for their qualified source scopes; this report does not relabel them as newly executed.

## Original native component admission

Native baseline base: `43adfbace9114b080439489523cbadf3d39510be`. Isolated branch: `codex/pinkha-completion-revision-bytes-20261204`.

The actual required dependency closure is two original source files:
- `PinkhaRevisionBookmarks.swift`, including the original complete store and comparison implementation.
- `PinkhaResearchMetadataStore.swift`, unchanged Git blob `a4b6578643c063e13aa66a37c8d8fd97467bc6e5`.

The existing test file, focused evidence-only `Package.swift` and run-specific runner complete the five input files. No test substitute or copied protocol was invented, and no production package/pin/resource change was required. All staged inputs remained unchanged during each execution. Across runs, the common product/test inputs differ only in the comparison source; the run-specific evidence runner changes filenames from baseline to final.

- Dedicated Mac: `/Users/m1/builds/pinkha-completion-revision-bytes-f3d749a0`.
- Xcode 27.2 / build 27B52, Swift 6.4.2, arm64 macOS.
- Explicit `DEVELOPER_DIR=/Applications/Xcode_27.2.app/Contents/Developer`.
- Two compiler jobs, original Swift 6 language mode, existing native XCTest.
- Private source/cache; the root-owned export cache and other native owners were not used.
- Native process/readback at 06:27:10 UTC found no remaining job in this owned workspace.

## Retained raw evidence

The original failing and final passing logs are both retained without rewriting.

| Artifact | SHA-256 |
| --- | --- |
| Baseline log | `2a63c88b9f446e2c2869105fb56f94f256488062b0368bba7e7545e1f16d367d` |
| Final log | `375d84182c269688453b3f95df21e9bb7bd35e67613e4c757620041177be0319` |
| Baseline input manifest | `3d6bf3dc0203055c56dc1882d25485cb11f4e90590591b46fe08648c083d6f26` |
| Final input manifest | `db56ddacb222d88afe27e87ca83bcb4c7d5b8acf7162cbf16492e4fca62c1fa3` |

The receipts include exact commands, dates, toolchain output and input-stability checks. `ownership-preflight.json` retains current Asana instructions, sorted canonical Heartbeat sessions, actual tracked/worktree hashes, original handoff and process checks. The engine sibling explicitly released the complete bookmark file/test after its integrated capacity fix; current shared inputs were not confused with the older original FINAL04/Mac worktree versions.

## Acceptance boundary

This closes only the reproduced original text-comparison defect and its two new native component methods. IDEA07 remains open for the original native checkpoint producer and full save/reopen/restore/Undo/permission/concurrent-edit acceptance. No native App, UI, physical device, full-package CI or release success is claimed. No extra CI workflow was manually dispatched.
