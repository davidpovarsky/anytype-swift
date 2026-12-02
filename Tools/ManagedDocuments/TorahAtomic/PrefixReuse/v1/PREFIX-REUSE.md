# Invocation-local reuse of an exact Torah causal prefix

Status: SOURCE_ONLY_NOT_COMPILED_NOT_RUN. Parent: e22f5db580795c62d86c8ab4da92c425a3c19b03. No acceptance flags change.

## Measured reason for this source change

The unchanged aggregate child failed under its original four-minute fixture context in R10 and R11. R11 reached the prospective Prepare at line656, then assertion657 received context deadline exceeded rather than structural.ErrLimit. The required no-journal, no-append and final-current-read assertions were not reached. Neither e22 nor this successor is qualified by that failure.

The retained R11 CPU profile has 240.102304583 seconds of wall duration and 242.48 seconds of sampled CPU at a 10ms period. The DATA-only standard-library decoder, its original vendored schema witnesses, output tables and attribution limits are pinned by:

/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r11-profile/profile-analysis-data-r1/index.json
SHA-256 8fe57d62f100b7d532d07003da0c86a66ed71c5820154d15d8d973d40fd5132b

Independent decoder/custody review:
contracts-audit-profile-r1/review.json, 18,660 B, SHA-256 10ddbeab591594188293ba56e23721a85ecf9c732dc2d7564d9639c66ef7f2a7.

The exact original VerifyInputWindow call sites show 26.61 sampled CPU seconds in the pure prefix fold and 6.39 seconds in its original complete projection digest: 33.00 of 34.81 seconds visibly attributed to that verifier. This supports avoiding identical repeated pure computation. It does not identify all cost: 150.08 seconds rooted at runtime._System has no native caller and remains unassigned. Race/sanitizer overhead is not removed, and no wall-time improvement or four-minute success is promised.

## Exact production scope

Only internal/object/torah_quote_projection.go changes, inside torahQuoteVerifyInputWindow. The initial checkpoint, seed, complete signed input set, limits, prepared-ID semantics and authority remain those of that one original private invocation. No new object field, public constructor, persistent cache, worker, journal, storage schema, RPC route or engine is added.

The function holds an array of at most two successful prefix results:

- An owned copy of the exact ordered native parent sequence.
- The original pure fold DATA needed by the semantic comparison.
- The digest returned by the original crdt.StructuralProjectionDigest.

Parent identity uses exact element-by-element string bytes and length. It has no delimiter ambiguity, hash collision assumption, order normalization or cross-invocation key. The fixed input window makes that exact frontier identify the same complete ancestor prefix. Its original ancestor traversal still happens on every candidate and still constructs the complete prefix slice.

An entry is stored only after the pure fold, original digest and the current candidate's separate semantic comparison have all succeeded and context remains live. It contains no candidate ID or candidate acceptance result. A later candidate must pass its own original semantic comparison. Errors and context failures are never stored. The two-entry replacement policy simply recomputes an evicted prefix and cannot reject input or alter a bound.

All entries disappear at function return. A new call, epoch, account, owner, frontier/window, limits or prepared candidate gets a new empty array. No entry is shared with the Object or CRDT Controller.

## Checks retained for every carrier, including a memo hit

The original evidence/decode/traversal/accounting block stays byte-identical and in the same order:

1. Context check and original InspectTorahQuoteNativeEvidence.
2. Every ancestor walk, original missing/self/input-set checks, and complete prefix construction.
3. Every visit count and original base, raw, decrypted, S2 decoded-buffer and aggregate logical-byte charge.
4. Exact baseline projection/frontier, source, quote/direction, selection/placement and complete-group comparison in torahQuoteSemanticJoin.

Only the pure fold and its digest can be reused after those checks. Context is checked before lookup/use, after a new fold, after a new digest and after the independent semantic comparison. If expensive work crosses cancellation, the actual context error is returned; no stale successful result is retained.

The final full-window torahQuoteFoldData in torahQuoteVerifiedBatch remains byte-identical and independent. Public read/capture/prepare authorization and current account/ACL/tree/frontier fences remain unchanged. Native per-item CID/raw/OrderId/AddSeq identity, original transaction/readback/CAS, source authority, cohort durable watermark, ordinary/encrypted replay and owner/drain behavior remain unchanged. There is no CRDT edit.

The original 64 MiB aggregate budget, 8 MiB accounting limit, 32-parent/256-event bounds and four-minute fixture remain unchanged. The memo does not discount repeated candidates or decoded bytes.

## Read-only callee/ownership review

- torahQuoteExpectedGroup reads materialized blocks/content and structural rows. Its sibling slice is newly allocated; generated positions, birth and guard values are new. torahQuoteWholeGuards clones field byte values.
- torahQuoteSemanticJoin constructs independent comparison encodings; it does not modify the stored prefix DATA or the actual native input.
- StructuralProjectionDigest invokes the original complete prepareStructuralProjection. That function copies and sorts owned ID slices, clones body bytes and returns a digest. This successor retains only the resulting string, not a mutable storage batch.
- torahQuoteFoldData returns a local original materialization/fold. The two entries retain no current authority or storage transaction. No cached batch is handed to a writer.
- The initial native history/epoch verification and the public reader/writer fences are unchanged. Prepared preflight uses its existing private copied future window; it never imports entries from the current-history call.

The manifest pins these exact unchanged callees. This is a source ownership argument, not an executed race or memory qualification.

## New focused native regression source

Both new methods live in one new internal/object/torah_quote_prefix_reuse_test.go file.

### TestTorahQuotePrefixReuseStillChecksLosingCandidate

The original fixture signs and ingests two valid same-operation siblings, reads their original projection, and then ingests a real signed same-prefix losing variant with a grammar-valid but impossible selection. The verifier must reject that candidate even after its prefix was used successfully. Appends and native heads remain unchanged by verification.

The input-visit order is selected only after capturing the actual complete signed epoch under the native tree lock. Every original CID, raw body, parent, OrderId, AddSeq and signature is retained. No native storage order, sequence, ACL grant or outcome is fabricated. The original fold still uses its own causal ordering.

### TestTorahQuotePrefixReuseSeparatesFrontiersAndInvocations

Three real sequential quote layers, each with two signed siblings, produce three distinct parent frontiers. All original ingests, ColdRestore calls and public current reads must succeed. Interleaved visits exceed the two-entry capacity and require correct recomputation. A separate reversed-sibling visitation call and a cancelled call cannot inherit candidate acceptance. A fresh live call and original public read must retain the exact shared result, appends and native heads.

This is in-process native ownership/replay. It is not an OS-process, network, Swift, HTTP or UIKit acceptance claim.

The new tests never inspect a private hit counter, construct a passing ACK, change a product quota or relax the original aggregate fixture. Their assertions detect semantic bypass, wrong-frontier reuse, missing inputs, changed state and stale acceptance across invocations.

## Finite affected-gate proposal — root execution only

The retained e22 source plan remains the pending affected baseline. R10 and R11 stopped in the aggregate child, so this packet does not convert the other planned methods into executed successes.

Add exactly:

- ^TestTorahQuotePrefixReuseStillChecksLosingCandidate$
- ^TestTorahQuotePrefixReuseSeparatesFrontiersAndInvocations$

to the original eleven unique top-level names already recorded in ReplayInvocation/v1/source-inputs.json. That is thirteen unique top-level names, eleven whole methods plus the two original partial-parent selections. The thirteen expected nested children from that original plan are unchanged; the two new methods contain no subtests. The exact existing aggregate selection remains:

^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$

It receives credit only for that child if it passes. No full-parent or unrelated suite credit is implied. The unchanged aggregate supplies the real repeated-candidate byte-accounting/ErrLimit/no-journal/no-append/current-read control. The two new methods target the new reuse risks. The retained original operation-collision, protected cohort/current authority, historical reader, cursor/error and encrypted controls cover the already changed e22 replay dependency.

Root can execute the aggregate first, then the finite selected remainder after reviewing source/input/resource admission. Use the original module, race, readonly, offline, GOMAXPROCS2/GOMEMLIMIT2GiB, bounded phase and original fixture deadlines. This source packet contains no runner or execution authorization. Previous passed methods remain attributed to their original immutable inputs; no broad replay or new corpus export is requested.

## Custody and unchanged inputs

The original torah_quote_native_test.go, including every aggregate body/assertion, is byte-identical to e22 and707:
37,053 B / SHA-256 6c19f81b32930e6f3c604495f50f79f17c334f729bb04821b6297ab4ab9c440e.

All ten original module/workspace lock bodies/modes, all original CRDT files, e22 replay files and current authorization code remain unchanged. The full source closure extends the exact retained e22 selection by only this new test and two documentation files, plus the one changed product body.

No Go command, compiler, test, native binary, SDK, service, Mac/Windows build, archive, cleanup or permission change is part of authoring this source.
