# Original PropertyDetails cache — complete snapshot publication

Task: https://app.asana.com/0/1219604672449660/1221280190828630

## Problem and change

The original `PropertyDetailsStorage.updateSearchCache()` removes the whole lookup dictionary and then inserts properties individually. The store is Sendable and supports synchronous reads. A reader can therefore observe an empty or partially rebuilt cache, even while the same native properties remain present. A batch of key lookups can also cross different publications.

The existing store now builds a complete dictionary before assigning it once to the original `AtomicStorage` primitive. Key batches capture that dictionary once. String and bundled-key lookups read the same published value. The original duplicate diagnostic and last-value handling, requested key order, repeated keys, Space keying and missing-property constructor are preserved.

The original zero-argument update path still reads the original `MultispaceOneActiveSubscriptionHelper`. Its synchronous read delegates to an internal rebuild entry, allowing the real store to be observed while acquisition is suspended. There is no alternate subscription, provider, model, SDK, persistent store or native write.

## Source and ownership

- Shared parent: `83eac610282470663ef9ae493070ee4576f07d49`.
- Fresh upstream develop: `7f4faf14b1d14274564a182c223d408527ce028f`.
- The original 4,160-byte production body is identical in both, Git blob `37c69725ac49d7ac7cc5949321a81704a7f45082`, SHA256 `922edb31022ad1764e8cab565c345e5b55f868c82808a049f973e90ec5c520a6`.
- Production edit: `Anytype/Sources/ServiceLayer/PropertyStorage/PropertyDetailsStorage.swift`.
- New genuine App fixture: `AnytypeTests/Services/PropertyDetailsStorageSnapshotTests.swift`.
- The current PBX file, Git blob `88772019f5aa881432cc6b1bea1fc4bb2a63c108`, binds the synchronized test root `AnytypeTests`. The distinct historical `AnyTypeTests` directory is untouched.

Fresh Asana, Git, Heartbeat and registered-worktree observations preceded the claim. GCP362/Mac1 408/Mac2 358 observed registration rows and all2,498 original child groups were complete; all three retained transports were closed. No exact-path dirt or new-fixture occurrence was observed. All18 physical source copies matched the original. Missing/unreadable records, historical alternate-object warnings and each bounded discovery cap remain unknown; this is not a blanket host or owner release. Private original inventories are retained by hash, not published.

## Upstream exception and rollback

This is a narrow correction to an original Anytype cache, authorized by the standing owner instruction in AGENTS.md and Root's exact current scope. A separate downstream adapter cannot make concurrent reads through this private original cache atomic; replacing the provider or DI would change a wider mechanism. The existing subscription helper/provider, DI, Services model, Core atomic implementation and all native producers are unchanged.

The five complete forward/reverse operations are in `whole-source-inverse-r1.json`; the complete product diff is also retained. Applying their inverse restores the original production body byte-for-byte. The new fixture can be removed independently. No existing worktree, raw evidence, cache, task history or owner identity was rewritten.

## Regression coverage and actual validation

Nine new XCTest methods exercise the real store and real PropertyDetails type:

1. Previous complete properties remain readable while the actual synchronous snapshot acquisition is suspended; the new complete state follows release.
2. Snapshot acquisition can itself inspect the previous complete cache, without a cache lock held around that callback.
3. Requested ordering, repeated keys and missing-property placeholders.
4. Same native key in distinct Spaces.
5. Retirement of removed properties while preserving remaining native fields.
6. Empty snapshot and existing missing-property semantics.
7. Bundled-key and string-key consistency.
8. Every native value in a 2,048-property snapshot, in forward and reverse request order.
9. Concurrent real publications and key batches cannot expose missing, partial or mixed generations.

Worker gates and joins are bounded in the fixtures. The complete source inverse was actually verified on GCP. **Swift compilation, all nine XCTest methods, native subscription execution, mounted App UI and physical iPad/iPhone acceptance are NOT_RUN.** No product-test PASS is inferred from source checks. No Native allocation or invocation occurred.

The fixture rebuild entry is part of the actual candidate's update path. It is not an unmodified historical baseline API; any later baseline comparison must explicitly bind a reviewed source-compatible acquisition seam, or use a qualified original integration route. No baseline test counts are predicted.

This defect is not claimed as the cause of the historical physical-iPad Add Property issue. That parent and its original App, persistence and device acceptance gates remain open. The separate original supervisor memory gate remains unqualified at24MiB; this source work does not alter or qualify it.
