# Original TaskStream finite completion

Status: SOURCE ONLY. The original baseline `808c5075ab260a57844ba2c5127c7e1299ec9ffe` and the candidate each contain the identical 13 new methods. Both cohorts are NOT_RUN.

This candidate changes only the original producer by adding its one-line deferred finish. Baseline parent and complete fixture bytes are retained.

Task: [1221207814312314](https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221207814312314).
Qualified starting commit: `ea0e5a6933b84704b931cc100fdf966cc6fe8d07`.
Original upstream: `anyproto/anytype-swift@7f4faf14b1d14274564a182c223d408527ce028f`.

## Problem and original contract

The original `AsyncStream.task` starts a real unstructured Task and forwards every yielded value to its continuation. Its termination callback cancels that same Task. When the operation returns normally, the continuation is never finished. A consumer waiting for the next value therefore has no natural end signal.

The exact current `ConvertDataStream.swift` is a real caller: after its finite input ends, its operation returns. Its unchanged `AnyAsyncSequence` type eraser also turns an input error into a nil next value using the original `try?`. These are concrete finite routes; no new throwing public API or downstream behavior is introduced.

The candidate adds one line inside the existing Task: `defer { continuation.finish() }`. It preserves the original signature, actor inheritance, task creation, buffering, ordered yields and termination callback. The only original production file in scope is `TaskStream.swift`; `ConvertDataStream`, `AnyAsyncSequence`, `AsyncToManyStream`, its getter, the Combine bridge, manifests, callers and dependencies stay byte-exact.

## Ownership and original-source approval

The Root task explicitly allocated this original completion repair after fresh Asana, heartbeat, Git, upstream and three-host exact-path checks. The current repository `CLAUDE.md` records standing owner authorization for scoped source edits and Asana/Git work and supersedes older repeated-approval wording. This is an original generic bug fix in the original function. A new wrapper would leave the existing original caller broken and require moving existing call sites. The source-only allocation is 64 MiB disk /256 MiB RAM. Native execution requires a separate reviewed resource grant.

The historical QL05 cancellation cohort remains accepted: 25,000 explicit cancellation/drain lifetimes with 75,000 ordered values. It did not test natural completion of a finite operation and is not replayed here. The old owner heartbeat is explicitly done. Missing/bare/error entries in the current host inventory remain UNKNOWN; the scoped claim does not release any foreign author, workspace, SDK, device or runtime reservation.

## Meaningful baseline and candidate cohort

The identical new fixture will run against the whole original baseline and candidate package. The 13 methods cover empty completion; exact ordered UTF-8 and duplicates; values buffered before a late consumer; a held producer yielding after release; consumer cancellation into a real held producer Task; early loop exit followed by release of its last stream and iterator; two independent streams; inherited MainActor context; real operation-capture lifetime with a positive held-capture control; finite and empty original ConvertData inputs; original throwing-input erasure; and 32 rapid finite original producers with independent completion.

Each test-created consumer, observer, watchdog and structured child is actually awaited. A two-second watchdog cancels a blocked test consumer for cleanup and marks timeout as failure; cancellation is never relabeled as natural nil. The gate intentionally modeling an uncooperative dependency is opened before cleanup completes. All correctness checks inspect original stream results, original cancellation context, original conversion calls, or a real capture's lifetime.

The original API does not expose its internal producer Task. The fixture observes that operation's return/cancellation and, in the capture case, probe deinitialization; it does not claim to await a hidden Task.value or expose a production test seam. A consumer breaking a loop while another copy of its stream remains retained is not assumed to terminate the producer. Rapid completion does not claim a forced onTermination-registration interleaving.

## Later native route and limits

The intended gate consumes the complete original `Modules/AsyncTools` package and unchanged Swift 6 manifest, including its original AsyncAlgorithms revision and all package sources. No foundation-only copied implementation, replacement cache, fake type eraser or edited manifest can establish this cohort. The exact available Apple toolchain, supported destination, resolver/artifact closure, bounded resources, owned processes and full result custody will be reviewed before dispatch.

Current runtime result: NOT_RUN. No compiler, generator, simulator, device, full application, native SDK, long-soak or performance qualification is claimed. The source-bound candidate must be reviewed before its baseline and candidate native attempts.

## Rollback

The production inverse removes the single added defer line and restores original blob `7d1de13ee796ccb727e08e473df02223da3387a9` exactly. Keep all failed baseline/candidate evidence. Revert the narrow isolated commit through a normal reviewed change if later evidence rejects the repair.
