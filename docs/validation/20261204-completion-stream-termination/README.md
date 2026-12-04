# Original AsyncToManyStream: safe subscriber termination

Date: 2026-12-04. Scoped Asana task: https://app.asana.com/0/0/1221155285424931.
Owner: completion-engine-6537eafe9cf646db8af3f54096e523ea; conversation conv-f3d749a0fdc446039333e82411318dfe.
Branch: `pinkha/completion-stream-20261204`.
Base: `253bc0b776156928c0c001257822a3f069a24522`.

## Implemented behavior

The original `AsyncToManyStream.finish()` held an `OSAllocatedUnfairLock` while invoking each Swift `AsyncStream.Continuation.finish()`. The stream's existing `onTermination` closure calls `removeContinuation`, which acquires the same nonrecursive lock. A native test of the original implementation crashed at that recursive acquisition.

The implementation now copies the existing continuations and clears the subscriber dictionary and replay value under the original lock. It unlocks before finishing the detached continuations. Old termination callbacks continue to use their existing subscriber UUID; they cannot remove a newly registered subscriber. This preserves post-finish reuse, bufferingNewest(1), subscriber cancellation, and replay reset. No terminal-state flag, replacement stream, new dependency or API is introduced.

Only these product/test paths change:

- `Modules/AsyncTools/Sources/AsyncTools/AsyncToManyStream.swift`
- New `Modules/AsyncTools/Tests/AsyncToolsTests/AsyncToManyStreamTests.swift`

`value`, `send`, `subscribe`, TaskStream, AsyncUpdateStream and other implementations are unchanged.

## Source and ownership

The original AsyncTools subtree is identical at downstream base above and freshly fetched official upstream `anyproto/anytype-swift` develop `7f4faf14b1d14274564a182c223d408527ce028f`. Their merge base is `d5650321577a209505a3277c8437b7608cff1cb9`; there was no upstream fix to reuse. The target's upstream blob is `bc1d5c764d11503ddc68b25a5416c13db87b45e1`, originally changed in `090c9d3792afae28657bab7b5716f70136569215`.

This is an UPSTREAM_OWNED correctness repair covered by standing owner instructions. Adapting a separate stream would not correct the existing original callers. The coordinating agent owns the source-provenance map composition for this exact upstream baseline and replacement; this leaf does not edit that shared map.

Fresh ownership checks covered QL-05 in Asana, live Heartbeat, peer Git trees/dirty state and actual processes. The original FINAL02 Mac checkout at `/Users/m1/builds/pinkha-final02-current-20261203/source` had the exact unchanged target at `3388e9ff`; the exact candidate was clean in verified peer source trees. This leaf was specifically reserved by the coordinator. Existing TaskStream stress and soak results were reused without rerunning them. No Journal, SDK, Foundation session, producer pin, editor, hosted workflow or other agent's source/cache was changed.

See `source-lineage-before.json` and `native/baseline-source-manifest.json`.

## Native validation

All commands used the original complete AsyncTools package on the existing Mac2, with an isolated source forest, SwiftPM scratch and cache. The package manifest was unchanged. Toolchain: Apple Swift 6.4 (swiftlang-6.4.0.34.1), Xcode 27.0 (27A266a), macOS 27.0 (26A428), arm64. Commands and precise wall-clock times are in each receipt.

| Phase | Actual result | Evidence |
| --- | --- | --- |
| Original finish regression | Original package compiled; test process crashed; Swift test exit 1; no timeout | `native/original-finish.log`, `original-finish-receipt.json`, `original-finish-crash.ips` |
| Original value concurrency control, TSan | One method passed, exit 0; instrumented binary was independently verified | `native/original-value-tsan.log`, `original-value-tsan-receipt.json`, `spm-build-stream-tsan-binary.json` |
| Fixed implementation, complete new test class | Four methods passed, zero failures, exit 0; no timeout | `native/fixed-finish.log`, `fixed-finish-receipt.json` |

The native crash report identifies `_os_unfair_lock_recursive_abort`, with `removeContinuation` (line 81), the subscribe termination closure (line 36), `AsyncStream.Continuation.finish`, original `finish` (line 74), and the new finish regression. Its AsyncToolsTests image UUID `902F01D3-4C18-37A6-AD6E-0FFEC78895C1` matches the owned original test binary, independently read with dwarfdump. The report's exception/termination fields are retained exactly; the observed Swift command exit was 1, rather than a timeout or a claimed specific shell signal.

Four distinct new methods cover:

1. Latest buffered value drains to both existing subscribers and each stream then closes; repeated finish is harmless.
2. Cancelling one subscriber preserves the other subscriber and its later finish.
3. Finish clears replay and permits an independent new subscription with its own initial and subsequently sent values.
4. A synchronized-start value reader/writer control completes with valid bounds and the final value.

The fourth method passed on the original implementation under a binary linked to libclang_rt.tsan_osx_dynamic and containing TSan read/write instrumentation. It did **not** reproduce a getter race. The original getter is still unsynchronized, no getter fix is included, and this one control does not establish general race freedom. The three termination methods are the functional regressions for this change; the control is not counted as a reproduced product defect.

Original finish job: `job_97ca3c6c66d8`.
Original value TSan job: `job_b64253aaffb1`.
Fixed class job: `job_c60723cb77ff`.
Sentinel wrapper success is not substituted for the actual command exits in the receipts.

## Dependency and byte identity

The real original manifest resolved AsyncAlgorithms revision 1.0.3 to `4c3ea81f81f0a25d0470188459c6d4bf20cf2f97`, and its allowed Collections dependency to 1.7.7 / `1fafba0208bc3daf47ecd707fc41d2f40c4337e7`. No production lockfile was changed. The generated standalone resolved file is preserved as evidence. It remained byte-identical across original and fixed runs.

All 13 scoped package/source/test files were checked before and after each phase. The fixed run also verified all 1,067 tracked dependency files unchanged and both dependency checkouts initially clean. These are actual file hashes, not a reduced surrogate module or an inferred successful compile.

| Artifact | SHA256 |
| --- | --- |
| Original production source | `77918135ff13a816cf65a204c2ee7939e8c7c15729039e3623cebe9b1a1c8098` |
| Fixed production source | `d7237b6274be25c4f0650749556c5cd3a77379af479cc4c688ce302a2d978c32` |
| New test file | `3dcaffe452ec0127d792c1ca038a11d3dadd51cda97c4ac56baa232a7ed7737c` |
| Original crash report | `066ee3446ccdc171754a1195e32ce4ceef5212798d34ce4bac79558a74e25b70` |
| Fixed raw log | `e7c00c26e3be49ef6291701d83b7b3ba7e2e960d81842d05344ba05acc1e14d4` |

The source Git replacement blob is `d2c5640db8a4230dc75422ab9f89f0e96c3bd7e0`.
The transferred native evidence archive SHA256 is `b2484c6cfea440c9ac24ba90f8d47b8ce41860dadc85394594021195768e82cf`.

## Acceptance boundary

This closes the demonstrated original stream termination crash with actual Mac native package execution. It does not claim iOS app acceptance, physical-device behavior, a complete AsyncTools race audit, broad QL-05 completion, SDK/writer/Journal completion, or TestFlight acceptance. Those remain independently owned gates. No existing broader acceptance state was changed.
