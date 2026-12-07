# Original VideoPreviewStorage — actual native qualification

The candidate passed all **10 native tests** on the original hardware Mac Catalyst route at **2026-12-06 20:44:39 UTC**. The preceding unchanged-product baseline executed the same ten method bodies and assertions and produced **5 PASS / 5 FAIL, with seven failed assertions**. The full candidate packet was sealed and read back at **20:50:15 UTC**.

## Product change and provenance

The allocated original product is `Anytype/Sources/ServiceLayer/VideoPreviewStorage/VideoPreviewStorage.swift`. Candidate blob `7375dca619d5c552eb9ad7c8cb1d2c8aa9ef8e6a` differs from the baseline seam blob `63ca768c8b4a6eabff0ecc85730c4e22ed4875a9` by retiring the successful completed Task immediately after its await and before the existing synchronous Cache write. There is no suspension between retirement and publication. The original Cache implementation, URL/CGSize key, native image generator, failure path, default construction and cache configuration are preserved. The optional concrete Storage constructor and internal nested key are the reviewed test seams.

A retained completed Task held its UIImage even after the real Cache removed that result. It could also return the old red preview after the movie was replaced with a green one, and hide deletion of the source. The candidate releases that completed task ownership while preserving concurrent same-key coalescing and ordinary cache hits. The original memory cache count limit is 100; this is not a disk-capacity limit.

## Actual phases

| Phase | Source | Native methods | Observed result |
| --- | --- | ---: | --- |
| Baseline R1 | `d5676b4f1795325050578cc2922e82078ceb345d` | 0 | Compile-only failure: synchronous AVAssetWriter finishWriting unavailable to this consumer |
| Baseline R2 | `3138037bc37331f5bae3962482778884150ef269` | 10 | 5 PASS / 5 FAIL / 0 SKIP; seven assertions |
| Candidate R1 | `abac1221258435fa0fb4656cf1e4130a691b306a` | 10 | 10 PASS / 0 FAIL / 0 SKIP; native/controller exit 0 |

These are separate native runs, not a combined 20-case qualification. The R1 compile failure, failed R2 custody reader, raw R2 runtime, R6 source-stage ancestry failure and all controller receipts remain preserved.

## Case mapping

| Original method | Baseline R2 | Candidate R1 |
| --- | --- | --- |
| `testCancelledCallerDoesNotChangeOtherCallersOriginalPreview()` | PASS | PASS |
| `testClearedOriginalCacheDoesNotHideDeletedSource()` | FAIL | PASS |
| `testClearedOriginalCacheDoesNotRetainCompletedTaskImage()` | FAIL | PASS |
| `testClearedOriginalCacheRegeneratesReplacedMovie()` | FAIL | PASS |
| `testConcurrentSameKeyRequestsUseOneOriginalCachedPreview()` | PASS | PASS |
| `testDistinctURLsAndSizesReleaseTheirCompletedResultsAfterEviction()` | FAIL | PASS |
| `testMissingMovieFailureCanRetryWhenRealFileAppears()` | PASS | PASS |
| `testNilOriginalCacheDoesNotHideReplacedMovie()` | FAIL | PASS |
| `testOriginalCacheHitStillWorksAfterSourceRemoval()` | PASS | PASS |
| `testRealCacheRemovalPositiveControlReleasesNativeImage()` | PASS | PASS |

The original positive control shows that real Cache removal can release a native image. The other controls exercise 32 concurrent same-key requests, actual source removal and replacement, distinct URLs and sizes, an initially missing movie followed by a genuine retry, an optional nil cache, and 16 real callers including one cancelled caller. No new prompt-cancellation behavior is inferred.

## Fixture source and retention boundary

The ten method bodies and their assertions are byte-identical between the actual R2 fixture and candidate. The shared MovieWriter helper already uses the supported original `finishWriting(completionHandler:)` API; the callback records native status and finishes its owned-file work before fulfillment. The separate serial submission queue fence joins queued producer work. This is not a claim that Foundation has released callback storage.

After the actual R2 run, the five failed-fixture directory/text witnesses were absent. The raw complete xcresult, executed Products and all **12 original MOV attachments** were preserved, but retention of the five directories is **NOT_PROVEN**. The potential timing of asynchronous failureCount publication is an inference, not a separately executed platform diagnostic. The baseline was not replayed to recreate absent artifacts.

Before the new candidate run, exactly two documented helper hunks removed failureCount-dependent deletion and retained every owned fixture after actual drain. The inverse restores the whole R2 fixture exactly. Candidate custody now proves **10 native text witnesses**, one per executed method, and **10 actual retained directories** with exact owner markers and before/after manifests. Their total file bytes are **16,902**, below the frozen 32 MiB allowance. The native export also includes **12 original movies**. Failure or incomplete drain continues to retain inputs.

## Original build and complete custody

The consumer uses Xcode 27.0 / Build 27A266a, the original hardware Mac Catalyst destination, jobs=1 and no simulator. The component copies the complete original service and fixture bytes; only the fixture's existing conditional import selects the consumer module. The real Cache 7.4.0 dependency is pinned to `24e47109e31b2031cb26e25cc1b81b607496066c`; all 90 tracked dependency files were bound and unchanged. Exact Sources/Tests membership excludes undisclosed automatic Swift target inputs.

Candidate custody binds **27 source inputs**, **90 Cache inputs**, **39 Build/Products nodes**, and the complete **104-node xcresult tree** outside reused caches. Twenty-nine actual native/controller/wrapper PID and process-group pairs were observed closed. The genuine attachment reader separately exited 0 and was closed. All source/dependency snapshots stayed stable. Kernel RSS values are individual high-water observations, not a sampled simultaneous physical peak.

| Packet | Bytes | Members | SHA-256 |
| --- | ---: | ---: | --- |
| Original R1 compile-only | 1,151,379 | 291 | `869c04d14e664e972c541c1fc25db964055699b1a6a3793fbcc978130bbc52fd` |
| Actual R2 baseline | 113,666,225 | 2,200 | `7ea0f13a3647bf8b138374162d4e1a02dad2b0c212a6cd61c15f835f3eb6cf49` |
| Actual candidate R1 | 1,782,804 | 499 | `34470819466afdca700c0409cfab57402db2c88ba7dc3f5878c799978cc9cd7f` |

All packet paths, manifests, source bindings, leases and native case identities are in `qualified-handoff.json`. Candidate receipt SHA-256 is `e423c82c0e344fdb6a7902cb42bb65f6e4dde8318617ec48e16c5f53d7e8a92e`; candidate archive manifest SHA-256 is `f2cb6b3369db2c913696a6ebc63f99a41cb8440c63899de96c077147df515440`.

## Source-stage history and delivery scope

R6 source staging stopped before checkout because a unique-base assumption contradicted the local Git graph. Read-only `merge-base --all`, parent chains and public object readback proved the two actual common ancestors c60fe404 and b5848943. R7 bound that exact set while preserving the candidate-ancestor check, exact allocated-path diff and original product/fixture identities. It passed at 20:41:20 UTC with zero compiler/generator/native calls. Both failed and successful stages remain in the final packet.

This publication adds only delivery documents and the exact reviewed controller/collector source. Product and fixture bytes remain those of qualified abac1221. Full App, mounted UI, automatic memory-pressure eviction timing and performance benchmarking remain outside this component qualification. No original SDK, caller or cache-policy ownership was assumed.
