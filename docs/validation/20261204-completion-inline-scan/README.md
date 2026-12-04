# Original inline parser: bounded suffix scanning

Task: https://app.asana.com/0/1219604672449660/1221157530183784

## Original behavior and narrow correction

The existing Host `AnyInlineMarkdown` is the single implementation used by the AnyUI typealias. The existing synchronous `AnyNativeEditor.swift:757–758` caller constructs this projection while assigning attributed text; no UI source is changed.

On original product blob `c3f41e3e7c445a55176fdf7beaf5de6fb0356f8b`, 8,192 unmatched opening brackets caused each opening bracket to scan the remaining suffix for a closing marker. Native projection took **9.963174374999653 seconds**. Both new functional tests passed on the original source: this is a measured performance defect, not a failing functional baseline.

The correction retains the original scanning loop and memoizes its hit or miss by marker and end bound. A later start may reuse that result only while it does not pass the found delimiter, and a start immediately following a backslash conservatively rescans. Distinct nested bounds use distinct cache entries. This avoids repeating identical suffix work without changing escape, link, anchor, mark, literal-text, or range semantics.

The fixed native projection took **0.0327546250045998 seconds** for the identical 8 KiB input. These are one bounded before/after observation on the same original native package graph, not a statistical benchmark or a timing-only pass threshold.

## Qualification

- Branch: `codex/pinkha-completion-inline-scan-20261204`.
- Base: `5402503c9806d27212597aca3fde628b77be2f5c`, freshly read from shared after the original ownership reservation.
- Product: only `Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyInlineMarkdown.swift`.
- New tests: only `Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/InlineMarkdownPerformanceTests.swift`.
- Native original Host package, Xcode 27.0 / Swift 6.4, Mac2. The complete four-module source forest contains 568 files. No substitute interface, manifest, lock, SDK pin, or native acceptance option.
- Baseline job `7e028158aac2`: actual exit 0, two methods passed, one 8 KiB case plus five small delimiter/escape cases and a scoped Hebrew/emoji anchor case.
- Fixed job `160d66b4b0ca`: actual exit 0, the exact same two methods and fixture bytes passed. Exact UTF-8 literal bytes, UTF-16 source selections, semantic text and anchor ranges are asserted.
- Baseline and fixed source/resource manifests are retained. Only the product source differs. Every one of the 568 inputs, the lock, and three original dependency checkout trees/status are unchanged across each invocation.
- Green raw compiler lines 116 and 118 show the actual changed original source compilation. Native test binary UUID changed to `A29C4F55-7BF3-3B59-85FD-EDCC50639543`.
- Dependency custody is referenced by hash from the already accepted preservation proof, avoiding a duplicate dependency manifest. Original Kit fc4, swift-crypto 3.12.3 and swift-asn1 1.7.6 remain fixed.
- No old test or previously accepted native suite was selected. This scoped native proof does not waive full-candidate CI, original App/editor, SDK/Heart, TestFlight or deployment gates.

## Preservation and ownership

Fresh Asana, Heartbeat, exact Google FINAL04 source checkouts, actual Mac FINAL02 source checkout, Git target status and process/capacity receipts precede the claim. The original five writer/test leaves, AnyApplicationSession, Journal, recovery activation, UI, SDK and native producer remain outside this scope.

The whole original product is restored byte-for-byte by reversing only the recorded cache insertion and replacement of the existing `closing` method. All other product bytes, public APIs and existing tests remain unchanged. The new test file is byte-identical between baseline and fixed runs.

`evidence-SHA256.json` lists literal native proof files before packaging. `source-invariants.json` records source and inverse checks. Raw logs and command/process/binary receipts are retained rather than summarized as broader acceptance.
