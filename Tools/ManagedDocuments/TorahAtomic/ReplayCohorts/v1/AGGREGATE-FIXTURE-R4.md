# R4 aggregate fixture: preserve the original UTF-8 source grammar

Status: **SOURCE_ONLY_NOT_COMPILED_NOT_RUN**. This is a fixture-only successor of `a07206c36358f497096c1f29b484750194f09ffc`; it does not qualify the pending aggregate case or either native vector corpus.

## Observed failure and exact cause

The retained R4 result is `/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r4/result.json`, SHA-256 `4d79e8c9edfc89e9aa61022bd6cafdb3bf349d29bc4e9b3eb2e29fdb2b579cd9`. Its private aggregate log is `02-sdk-aggregate-budget-only.log`, 1,342 bytes, SHA-256 `355d0864ae3b1358cda7785f088cf7f67d4822796a4d0a17a6321e97909fd454`. The selected child failed after 1.28 seconds (parent 1.29 seconds) at original fixture line 465 / helper line 202 with `structural: invalid Torah quote compound data`. There was no wrapper timeout.

At the exact R4 source:

- `internal/structural/torah_quote_types.go:186–189` requires nonempty, valid UTF-8 in `OriginalCarrier`. At lines 196–205, the complete source capture has a separate 65,536-byte bound.
- `internal/object/torah_quote_read.go:149–151` calls that original source validator; `CaptureTorahQuoteInsertion` calls this ownership validation at lines 163–165 before taking the tree lock or evaluating the current native candidate.
- The aggregate fixture at lines 459–464 assigned raw SHA-256 digest bytes directly to the carrier. Mechanical reconstruction of iteration zero yields 60,000 bytes, SHA-256 `f318ce548f2b40fbea543f79c88b4a121f66e536d5834eb421a1be42f98c9fa1`; UTF-8 decoding fails at byte zero. This is a deterministic source-input calculation, not a Go or native execution.
- The observed error therefore comes from invalid fixture source DATA. It does not establish any defect in the aggregate-budget fence.

## Narrow correction

Only the aggregate child and its standard-library import change. The child encodes 45,000 deterministic digest bytes with `base64.StdEncoding`, producing exactly 60,000 ASCII/UTF-8 carrier bytes. It checks that length and calls the unchanged `structural.OwnTorahQuoteSourceCapture` before the existing actual capture.

Iteration-zero encoded carrier SHA-256 is `c50fa943511f4cf0d0984b63582af52610f38b9e4828eda8a01fce181c7a3d31`. The complete source charge is 60,031 bytes: 60,000 carrier bytes, 27 provider-ID bytes and four original anchor bytes. The original finite source grammar treats the carrier as opaque UTF-8; this fixture does not certify an external provider serialization or source authority.

The production 64 MiB aggregate-prefix limit, 8 MiB history limit, 256-event limit, four-minute fixture context, 64-attempt ceiling, original signed append path and existing typed-limit/no-journal/no-append/current-read assertions are unchanged. The already-authenticated `before.Editor` remains the capture input. No claim is made about the eventual refusal iteration or elapsed time until the actual selected gate runs.

The only source delta outside this guide is `any/.runtime-artifacts/sdk-source/internal/object/torah_quote_native_test.go` (before SHA-256 `a5232c2b648d85be20b388647fbe17104b50e3b6734fd90f1de4ba0acc723231`; after `223345d754eb8a93cb1f1b527e56243723a133c7d3733f10ffcae50a39f0c6e4`). All production files and ten original module/workspace locks are byte-identical to the parent.

## Preserve the actual passing cohorts

The 25 passing top-level method bodies are unchanged by this correction. Their execution credit remains with these original receipts; neither whole result is relabeled PASS:

| Receipt | Source | Passing scope | Result SHA-256 |
|---|---|---|---|
| `native-r3a/result.json` | `37a8085fb354a1c467997b1d7f590f0c382d1874` | Storage 3, CRDT 4, migration-intent 2, structural 1 | `f79213cae0d6d7de69ab692f66e929bd44b8e325511ef95d64df8ef908a3a859` |
| `native-r4/result.json` | `a07206c36358f497096c1f29b484750194f09ffc` | Object 15, including both operation-closure children | `4d79e8c9edfc89e9aa61022bd6cafdb3bf349d29bc4e9b3eb2e29fdb2b579cd9` |

The source-check receipt records exact unchanged method-body hashes for all 25 and exact ten-lock hashes. Historical R1/R2 successes and failures remain on their original sources; no blanket rerun is requested.

## Exact remaining six selections

These are a proposed finite continuation, requiring root review/admission. No runner or execution is created here.

| Original module and package | Anchored selector | Scope |
|---|---|---|
| SDK, `./internal/object` | `^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$` | One selected child plus its parent marker. No whole-parent or unselected-sibling credit. |
| SDK, `.` | `^TestTorahQuoteNativeSourceReaderDowngradeAndRevocation$` | Previously unexecuted Reader and actual seven-role export. |
| ANY, `./internal/pinkha/migrationnative` | `^TestTorahQuoteActualANYStorePreparedReopenAndCompoundRead$` | Both `creation-v2` and `source-v1` children must run and pass. |
| ANY, `./internal/pinkha/migrationnative` | `^TestStructuralEditorCompleteActualANYStoreEditingAfterQuote$` | Both `creation-v2` and `source-v1` children; actual eighteen-role export. |
| ANY, `./internal/pinkha/migrationnative` | `^TestStructuralKeyboardActualANYStoreReturnBackspaceAndColdIntent$` | Previously unexecuted affected original keyboard Store control. |
| ANY, `./internal/editor` | `^TestAllocateRun_Monotonic$` | Previously unexecuted original allocator control. |

Reuse the reviewed original four-module workspace, exact pinned Go, readonly/offline dependencies, race detector, two jobs, original phase deadlines and process-identity/drain mechanism. Capture all nested FAIL/SKIP markers; any selected failure or skip prevents qualification. New export roots must be fresh and absent, with the actual source/input binding. A manifest alone cannot qualify a native corpus.

This change executes no compiler, test, SDK, helper or service and performs no Apple, fleet, archive or cleanup action. Original `t.TempDir` cleanup remains unchanged; within-test owner reopen is not an OS-process restart.
