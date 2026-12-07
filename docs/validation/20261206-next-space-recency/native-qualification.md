# SpaceRecency: preserve concurrent interaction updates

## Actual result

The original component executed the same nine XCTest methods twice. The baseline at `2715695077e13322462990f688c1874d26f6a092` produced **5 passes, 4 failed methods and 5 assertion failures**. The candidate at `0abb333723cb644c4a2903c156803700488eb616` produced **9 passes, 0 failures and 0 skips**. The candidate native process ended at **23:03:58.826477 UTC on 6 December 2026**. The full original result bundles, build products, source, dependencies and native defaults attachments are sealed for both runs.

The accepted scope is one `SpaceRecencyStorage` instance. Its existing generic `UserDefaultStorage` getter and setter each protect their own access, but their two separate locks do not make a caller's whole read–modify–write atomic. Concurrent calls could read the same dictionary and overwrite one another's completed updates. The candidate holds a per-instance `NSLock` around that original mutation and releases it with `defer`.

The default constructor, original defaults key, encoded dictionary schema, `Date.now`, public methods, callers and DI are preserved. The only constructor seam accepts the original concrete storage for owned native fixtures. The generic storage implementation is byte-identical.

## What the original runs observed

| Original method | Baseline saved entries | Expected / candidate entries | Actual worker completion | Baseline → candidate |
|---|---:|---:|---:|---|
| Concurrent distinct spaces | 179 | 513 | 32 | Failed → Passed |
| Repeated and distinct spaces | 32 | 258 | 16 | Failed → Passed |
| Concurrent readers and writers | 107 | 257 | 17 | Failed → Passed |
| Reload through new original storage | 40 | 256 | 16 | Failed → Passed |

The first method had two original assertion failures: complete keys and per-entry date checks. Each of the remaining three failed methods had one final completeness assertion failure. The concurrent-reader snapshot checks themselves passed in the baseline; the final dictionary was incomplete. This distinction is retained in the raw cases and logs.

The other five controls passed in both original runs: empty storage does not create a persisted value; an empty identity preserves exact existing encoded bytes; one interaction uses the current date while retaining other spaces; a returned dictionary remains independent of later changes; and separate original storage keys remain isolated.

The whole 13,045-byte nine-method fixture is identical across baseline and candidate, Git blob `d684d6f7c3326057c81dacdd4e7a73321f4c1502`. It uses real original `UserDefaultStorage`, genuine Dispatch workers, UUID-owned keys and an owner marker. Every worker group is bounded and joined. Incomplete drain retains the fixture. Before the successful two-key cleanup, `keepAlways` attachments retain the exact original persisted bytes and explicit completion witnesses.

There are ten fixture instances because the separate-key test owns two independent instances. Each native run retains **20 text witnesses and 14 encoded defaults payloads**. The baseline additionally retains four native issue-description attachments; its five assertion failures are counted separately. The candidate has no issue-description attachment. The complete candidate witness parser independently checked the four final dictionary counts above.

## Genuine original dependency route

The component builds the complete original **AnytypeCore, Logger and AppTarget** packages, all 68 local files, with original package manifests and default protoc behavior. It consumes the actual Pulse, swift-log and swift-protobuf pins in `delivery.json`. Both runs bind 1,028 dependency entries (1,026 files and two symlinks) plus 87 original compiler-artifact files. No copied storage implementation, replacement package, altered original manifest or generated resolver lock is used.

Execution used the installed Xcode **27.0 / 27A266a**, actual arm64 hardware Catalyst destination, one build job and no simulator. Baseline and candidate use the same fixture and genuine dependency graph. The baseline manifest has 93 captured source files and the candidate 97; the difference is the reviewed source/controller metadata added before the candidate, not a changed fixture or original package.

The baseline used a 2.5 GiB incremental disk allowance. Its closed artifacts supported a 1 GiB warm candidate allowance: 925,385,235 measured-and-reserved bytes with 148,356,589 bytes of headroom. Only the controller's `OWN_DISK` constant changed; all 28 functions are byte-identical. The candidate retained 2 GiB RAM and every canonical OS, foreign-owner and peer reservation. These are incremental admission estimates, not a claim of exclusive APFS allocation or permission to delete retained caches.

## Complete custody

| Packet | Bytes | Members | Full phase nodes |
|---|---:|---:|---:|
| Actual baseline | 154,194,451 | 3,795 | 3,728 |
| Source R1 admission refusal | 335,489 | 39 | Not a native run |
| Actual candidate | 38,944,380 | 1,981 | 1,902 |

Both native packets include all **125 build-product nodes**. The complete original baseline xcresult has 1,952 nodes; the candidate has 122. The counts differ because the actual failure result contains additional native diagnostics. Neither result tree is truncated or reused as the other's result. All archive members were streamed, hashed and read back with exact type, mode and symlink-target checks.

The baseline packet SHA-256 is `2fc6882baca6c9f4fb464fea599157a2989f66e0a052aa59982c59a2f5eee617`. The candidate is `04c303db4a5293302320dffa9cceee8631513417c07a8aa36f2d30760b43e8b7`. Exact paths, manifests, raw receipts, source witnesses, finished leases and case bindings are in `delivery.json` and `native-manifest-bindings.json`.

The candidate's independent closure at 23:09:10 UTC observed all 42 original command/controller/wrapper PID and process-group identities absent, three owned locks free and both leases finished with verified closure. The separate original xcresult attachment reader also returned and closed. The final candidate seal completed at 23:16:43 UTC, followed by successful transport return. All native and custody allocations were released. Source, binaries, caches and raw evidence remain retained.

Kernel RSS values are individual high-water observations; they are not sampled simultaneous physical-memory peaks.

## Source preparation history

Source R1 was refused at the measured disk gate before checkout, merge, native child or own lease creation. Its actual controller exit 1 and original outer-reader exit 125 are retained. The latter reader expected a lease even for a pre-admission refusal. Independent proof confirmed zero mutations, no lease, all owned processes closed and unchanged original inputs. The 39-member failure packet is preserved.

A distinct reviewed source R2 followed new actual capacity evidence. It normally merged qualified Root `e57f1c8a` into the candidate, preserved the original product/fixture/module bytes, and publicly read back `0abb3337`. Its 69 command identities, controller, wrapper and transports closed. The source R1 failure was not rerun or relabeled.

The earlier baseline source-freeze outer-reader boundary also remains explicit in the baseline packet's `metadata/historical-source-freeze-readback-boundary.json`. It is a source-reader history item, not a native test result.

This final publication adds documentation and retained reader source only. The physical source remains at the exact native-qualified candidate commit; no final-document checkout or native replay was performed.

## Qualification boundary

This establishes concurrent update preservation for the original per-instance service and its original concrete storage dependency. It does not establish cross-instance or cross-process atomicity, power-loss durability, TSan coverage, a speed improvement, middleware acknowledgment, full application execution or mounted UI behavior. The original default singleton integration remains unchanged. Root's independent full-packet verification and normal source intake are separate gates.
