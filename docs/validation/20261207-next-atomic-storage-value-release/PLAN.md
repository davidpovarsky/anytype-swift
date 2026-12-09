# AtomicStorage: release a replaced value after the original unlock

## Scope and source status

Task 1221258535194862, owned by agent-ebb7b5e133444fe2b05edab1e3730b6d under Root source grant 65ec2f5408df6680816029f7ac52bbc096c74ddbf495b19bacb1330e86761cdc. Base is 83eac610282470663ef9ae493070ee4576f07d49. The isolated branch is codex/chatgpt-wave15-next-atomic-storage-value-release-20261207.

The only production edit is the value setter in Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift. The new fixture belongs to the existing AnytypeCoreTests target. All other additions are under this validation directory. Existing Core40 inputs, Atomic<Value>, AtomicPublishedStorage, original SDK workspaces and all other producer branches remain separate and unchanged.

Compiler, grammar, native baseline, native candidate, application behavior and performance are NOT_RUN. There is no Mac/source-stage/native allocation. Current source allowance is 160 MiB disk / 256 MiB RAM. No cache, worktree, process, lease, archive or evidence retirement is authorized by these files.

## Original behavior and the narrow correction

The original setter locks its OSAllocatedUnfairLock, assigns storage = newValue, and unlocks in defer. If that assignment releases the final strong reference held by the old generic value, its deinit can run while the original lock remains held. A deinit that waits for another thread to read or write that same storage can therefore block that second operation. This is source analysis; it is not an observed baseline result.

The candidate copies the original stored T into previousValue while holding the same lock, performs the same assignment, unlocks the actual original lock, then applies withExtendedLifetime(previousValue) outside the lock. This extends the old value's lifetime through unlock. It does not add a different storage implementation, substitute a recursive lock, change the public API, or move the assignment outside the lock. The getter, initializer, access closure and file suffix are byte-exact to the original. The full one-block inverse reconstructs all 700 original bytes.

The setter is nonthrowing. Its assignment and explicit unlock remain in the same synchronous operation. One additional T value is retained for this operation. Copy/retain and destruction cost depend on T; this source change does not establish a general constant-time, throughput, latency or memory-performance result. A destructor may run while another thread observes or changes the already installed new value. The reentrant-write fixture records that actual resulting value instead of assuming the outer setter owns a later exclusive snapshot.

## Original-type fixture

AtomicStorageReleaseTests imports the public original AnytypeCore module. It never replaces the lock, reads private storage, injects a production seam, copies the product implementation, suppresses an assertion or treats an eventual drain as a passing timeout.

Ten methods are frozen identically in the fixture-only baseline and its direct candidate:

| Method | Actual behavior recorded |
| --- | --- |
| testSequentialSettersReleaseEachReplacedReferenceAfterUnlock | Two separate, fully drained replacements; each actual deinit reads the new value and finishes before its originating setter returns. |
| testNilSetterReleasesTheLastOptionalReferenceAfterUnlock | Last optional reference is removed; the deinit's original getter observes nil. |
| testNonoptionalReferenceSetterPermitsReentryDuringDeinit | The same lifetime boundary for a nonoptional generic reference. |
| testReferenceInsideAValueIsReleasedAfterUnlock | A value-type envelope owns the last reference; the callback uses the unchanged original access closure. |
| testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue | Three real element deinits each observe the complete replacement array [5, 4]; no unspecified element-destruction order is asserted. |
| testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt | An actual getter snapshot preserves the old object through a completed setter; explicit later external release causes exactly one deinit. |
| testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval | Same-instance assignment does not destroy the still-stored object; a later removal is the tested release. |
| testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns | A separate callback worker reads the installed value, writes another real value, then reads it; that write remains the final value. |
| testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter | A held original access closure mutates and returns its prior value, then a contending setter completes; the original inout/return contract stays intact. |
| testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference | Four distinct started workers perform 48 real writes and 96 original get/access observations; whole-value coherence, exact worker membership and all 48 final releases are checked. |

Seven methods target release/reentry. The snapshot, access and concurrent-coherence methods also provide controls for preserved original behavior. No expected baseline pass/fail tally substitutes for actual output.

## Bounded deinit and worker lifecycle

A real Swift reference has an immutable id and a deinit closure. Installation and observation helpers use separate non-inlined call scopes so their temporary references do not intentionally remain outside the storage during the tested assignment. A retained getter snapshot is introduced explicitly only in its own control.

Each deinit launches a separately owned Foundation Thread. That reader records its actual Darwin thread id, signals that its body entered, calls the same original storage API, records the observed value and then signals return. The deinit waits at most two seconds for entry and two seconds for return. It records those two immutable outcomes before its own callback ends. A later read after the original setter unlocks cannot change a recorded timeout into success.

No callback recursively acquires the unfair lock on the same thread. The fixture checks actual positive thread ids, distinct reader/destructor identities, exact destructor/originating-operation identity, exact id membership and event ordering. All assertions run on the test thread after the observations are retained. Structured XCTest attachments keep the actual records, including any failure or incomplete state.

ASRWorkers enters its DispatchGroup before starting each Thread. Its drain has one 15-second deadline. Group completion alone is insufficient: it then waits for every owned Thread's isFinished property. The original storage is not read or cleared after an unresolved drain. Objects, witness and Thread handles are retained in a dedicated failure-only registry, preserving the failure instead of forcing an unlock or releasing a potentially active context. Successful drain releases completed Thread handles outside the observation lock.

The access control's 100 ms nonreturn observation is explicitly bounded evidence, not a claim about all thread schedules. Every wait has a failure assertion or a retained failure record. The concurrency start gate is released for every worker even when entry times out. There is no sleep/yield used to manufacture a native PASS.

## Ownership evidence and baseline lineage

Root's three-host audit observed 351 GCP, 365 Mac1 and 350 Mac2 registrations, with no dirty exact-scope path. All 39 observed physical AtomicStorage copies have the same original bytes. Three damaged metadata worktrees and the 20,000-directory discovery bound remain UNKNOWN/protected. This source grant authorizes a new isolated branch; it does not infer release of those owners or authorize modification of an existing worktree.

The baseline is a normal child of base83e adding only this new fixture and validation records. Its live production AtomicStorage remains the original 700-byte blob. The direct candidate changes only that production file to the reviewed setter. The fixture and Package.swift are identical on both revisions. A later docs-only commit may record exact publication/readback evidence without changing either immutable source revision.

## Later validation, still unbound

Any execution must use the whole original AnytypeCore package and its actual original Apple target/toolchain/dependencies. It must preserve the frozen Core40 route and all original producer ownership. No alternate package, copied AtomicStorage, stubbed lock, custom app host or Linux substitute is an acceptance route.

A separately reviewed plan must bind the exact original package source map, dependency and toolchain identities, original package-resolved inputs, current leases/owners/peer forecasts, actual process ownership/cleanup, finite compiler/test deadlines and full result custody before one baseline attempt. Only after its real terminal outcome and complete closure may a separately allocated direct candidate run. Both run the same ten methods; all actual assertions, failures, skips, crashes, timeouts, thread records and drains are retained. No automatic retry is authorized.

The earlier export filename Core12 result and its App2 NOT_RUN gate are unrelated. Punctuation's original failures and all other retained native packets are unchanged.
