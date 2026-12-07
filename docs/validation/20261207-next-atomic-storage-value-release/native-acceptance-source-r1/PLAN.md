# AtomicStorage: original Atomic10 native acceptance — source preparation

Status: SOURCE ONLY / UNBOUND. Task 1221258535194862; preparation grant c4b59f273f5c3c8f6dace25bd2b0811a51b0d3cd3a672a80ff346948d1aab0a3. No compiler, Mac source stage, native test, cache reuse, Root integration or resource reservation has occurred.

## Exact source and original test target

| Cohort | Public source | Package files | Package bytes | Product |
| --- | --- | ---: | ---: | --- |
| Original baseline | 523cfc1622fa9b7ea749fb4b95b0f8f6d614e771 | 69 | 150,664 | Original 700-byte AtomicStorage, SHA 5197893967990bb38bcbc9d6584f4b52eff3e7624ff2a9f6c7ff8e18e6789add |
| Direct candidate | e1d56f2a1474cb486e1acd475670470fe6b7be5a | 69 | 150,745 | Setter-only 781-byte AtomicStorage, SHA 9f2f32536771c7683d4228007f8693164d7740a542eacefe4e33f311efb961ee |

Both are based on qualified Root 83eac610282470663ef9ae493070ee4576f07d49. The candidate is the direct child of the fixture-only baseline. The sole package difference is the original AtomicStorage setter; all 68 prior package files are accounted for, and both cohorts contain the identical 27,334-byte AtomicStorageReleaseTests.swift, SHA a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946.

The original AnytypeCore, Logger and AppTarget package bodies are materialized completely. Original Package.swift files, all 47 production Swift files, the six existing test files, the new seventh test file, targets and dependencies are preserved. The actual target remains AnytypeCoreTests. No copied AtomicStorage, substitute module, package, Xcode project or test target is introduced.

The full package maps bind every path, Git mode, Git blob, byte count and SHA-256. Their retained bodies were checked against the complete current public baseline/candidate Git trees. The original 80-entry App Package.resolved is unchanged. The consumed Pulse, swift-log and swift-protobuf revisions bind all 1,028 tracked dependency entries: 1,026 regular files and two original literal symlinks, 34,704,669 tracked bytes. Full public Git tree membership was checked again; this is source evidence, not an actual resolver checkout. The real resolver must create its own three-pin package lock. The original default protoc binary artifact remains enabled and its actual downloaded artifact tree must be retained and compared.

## Ten identical original-type tests

- testSequentialSettersReleaseEachReplacedReferenceAfterUnlock
- testNilSetterReleasesTheLastOptionalReferenceAfterUnlock
- testNonoptionalReferenceSetterPermitsReentryDuringDeinit
- testReferenceInsideAValueIsReleasedAfterUnlock
- testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue
- testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt
- testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval
- testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns
- testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter
- testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference

The fixture exercises original public AtomicStorage with reference, optional, value-contained reference and array values; getter snapshot ownership; assigning the same instance; deinit reentry into the original getter, access and setter from separate owned Threads; and concurrent whole-value reads and mutation. Every actual bounded deinit wait is recorded before its callback returns. Later draining cannot turn an observed timeout into success. A callback signal is not a Thread join: every owned Thread must actually finish before later storage reads. Unresolved contexts and Thread handles remain retained, with the actual timeout/failure preserved.

No same-thread recursive unfair-lock access is introduced. The fixture also observes destructor exit relative to the original setter return; that is a future native observation, not a universal upper-bound claim about Swift ARC. withExtendedLifetime keeps the replaced value alive through the explicit original unlock. The actual compiler/toolchain may expose a source or lifetime assumption, which must be reported without weakening the identical baseline/candidate fixture. Source reviews and Python control checks do not count as Swift execution.

## Original route and finite lifecycle

The parent is the reviewed Dictionary controller fcc01ca5420fa012b972a0ba4ac3bbba77a65ff9ef05436bd02ff732e6a6b57f and its review-bound original outer at a6ee66087bad634b28a626a226ea414571d9becc. This reuses reviewed process and custody source; it does not imply a successful Dictionary native run or an Atomic runtime result.

All 14 original inner process/closure functions remain byte-exact. The retained Popen objects, masked spawn/registration, sole wait4 reaper, permanent signal-authority retirement, same-PID exec, strict SSH, file-backed large observer input and cooperative cancellation remain. Each derived runtime body has a full position- and intermediate-hash-bound forward/reverse inverse to the exact parent. Changed definitions and the candidate-only prerequisite helper are identified separately.

The actual command path remains Xcode 27 / Swift 6.4, original AnytypeCore scheme and the existing arm64 hardware Mac Catalyst destination. The only test selector becomes AnytypeCoreTests/AtomicStorageReleaseTests; no parallel test workers or simulator are introduced. Original resolve 240 s, scheme 90 s, destination 90 s, native 900 s, overall controller 2,100 s plus original 180 s hard cleanup, supervisor 2,340 s and GCP outer 2,640 s remain unchanged. Per-method Xcode limits remain 30 s default / 60 s maximum.

The original source, dependency and resolver-artifact checks run before and after the actual native command. Every original native case must be read from the actual XCResult with exact ten-member membership, counts and results. Raw resolver/compile/native exits, assertion failures, skips, incomplete method sets, missing result bundles, cancellation and closure errors remain distinct. Baseline failure is not assumed. A zero exit only qualifies when all ten actual methods, original source/dependencies/artifacts and complete custody checks also pass. Existing XCTest attachments stay in the complete original XCResult.

The parent full-custody path retains every logical byte, actual node and regular-file hash, including original private generated outputs. It is bounded by the same finite phase and allocated-disk accounting. Sparse cache files may have much larger logical than allocated size; a custody deadline or capacity failure remains a real retained failure and can require a separately reviewed custody phase. It never authorizes replaying tests or deleting original outputs.

## Separate phases and enforced candidate dependency

Baseline and candidate have separate create-only control and private work paths. They never run automatically in sequence.

| Cohort | Mac control leaf | Private original package/cache |
| --- | --- | --- |
| Baseline | pinkha-next-atomic-storage-controls-255b921a/native-baseline-r1 | pinkha-next-atomic-storage-baseline-r1-255b921a |
| Candidate | pinkha-next-atomic-storage-controls-255b921a/native-candidate-r1 | pinkha-next-atomic-storage-candidate-r1-255b921a |

Both native specs have executionBinding=null. Their prospective allocation records have authorized=false; launch specs have SOURCE_ONLY_UNBOUND_NO_NATIVE_AUTHORIZATION and null actual grant/review fields. The original launch code rejects those records before creating the GCP attempt or any SSH. The native controller also rejects an unbound execution binding before phase, lock, lease, package or cache creation; bootstrap rejects it before any control write.

The candidate additionally has baselinePrerequisite=null and one deliberately absent, unbound input named accepted-baseline-disposition.json. The candidate pre-phase helper requires the complete exact Root-disposition bytes and hash, the original baseline source, and a separate actual Root allocation that explicitly qualifies all ten baseline methods and the same disposition hash. This helper does not guess fields in a future raw receipt or infer a native result from a finished lease. The Root grant must be based on the actual complete baseline evidence and closure. A refusal or compile-only result cannot satisfy the ten-method qualification. The prerequisite is not a new test harness.

Candidate runtime bodies retain the controller filename for lifecycle compatibility; their source, cohort, output statuses, attempts, directories, method bytes and future allocation gates are explicitly candidate-bound. The actual baseline bytes and all physical caches/evidence remain protected. No current workspace is reused or modified by this proposal.

## Resource planning and future admission

Current actual PDF allocation remains source 160 MiB disk / 256 MiB RAM, Native 0. Each future cohort proposes the unchanged whole-package Dictionary allowance of 2,560 MiB native disk / 2,048 MiB native RAM plus that source allowance; proposed totals are 2,720 MiB / 2,304 MiB. These figures are forecasts for review, not reservations or authorizations.

The currently recorded Mac peer source floors are Root 256/256, Engine 64/256 and Research 64/256 MiB. Research's temporary GCP publication allowance is distinct from a Mac phase. All future peer execution/evidence bindings remain null and must be refreshed after the actual queue boundary. Core40, other owners, unknown records and original device reservations remain untouched.

Original canonical accounting 77ffe281 and its three exact proof inputs are unchanged. Fresh runtime admission retains every nonterminal/unknown owner obligation and positive forecast, including original four-GiB OS disk and two-GiB memory guards. The unchanged bootstrap and inner gates must pass actual host identity, policies, source boundaries, disk/RAM and no existing private phase. No fixed free-space observation is claimed by this source preparation.

## Required next gates

1. Complete source/public readback and separate whole-source review, including the original Thread/deinit fixture. Preserve any concrete findings and all existing source versions.
2. Bind actual current peer evidence and exact one-use Root baseline allocation in a distinct successor; leave original templates unchanged.
3. Run the original ten-method baseline once only after the actual grant and fresh canonical admission.
4. Retain all actual logs, XCResult, source/dependencies/cache metadata and physical custody; independently close every owned process/lease and obtain Root's actual baseline disposition.
5. Only then bind the candidate prerequisite and fresh separate one-use candidate allocation. Run the identical ten-method cohort on the direct setter candidate.
6. Report observed methods and all remaining native/application/performance gates honestly. No component result establishes whole-App behavior, app-hang elimination, performance improvement or all-schedules correctness.

No invocation, test result, package/cache reuse, Root ref mutation, source-owner release or physical deletion is part of this preparation.
