# Atomic baseline R4 — actual custody and original witness qualification

Actual baseline remains **3 passed / 7 failed / 0 skipped**, native exit **65**. The original wrapper also failed its 24 MiB limit at 31.625 MiB. Neither failure is converted to success by the complete custody read.

The single Root-authorized R3 read job_9aba3958a88b completed with exit 0 in 11.11 seconds. It streamed and compared all 11,888 members of the original 538,324,203-byte archive (SHA-256 682918412cb143080a1e8b74f712b4aa20ecd977f505d81eea61c541bd19219f) and all original live trees, 237 bindings, all 198 retained raw bodies, 91 numeric identities and 3 locks. No archive was copied to GCP, and no source/cache/lease mutation or Native invocation was made by the read.

All 40 selected bodies (2,295,268 bytes) are retained exactly, including the first physical bootstrap receipt. The original 39 selected files are 718,799 bytes. The full original 7,314,839-byte stdout is retained losslessly as gzip and verified after decompression.

## Original witness semantics

The original XCResult export manifest uniquely assigns all 21 JSON witness attachments to the 10 original XCTest methods; the manifest itself is the twenty-second file. All 22 bodies total 23,032 bytes. The same original 27,334-byte fixture (SHA-256 a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946) is frozen for baseline and candidate.

| Original method | Actual result | Original attachments |
|---|---|---|
| testAssigningTheSameInstanceDoesNotReleaseItBeforeLaterRemoval() | Failed | 3 |
| testConcurrentOriginalSetGetAndAccessKeepWholeValuesAndReleaseEveryReference() | Passed | 1 |
| testDeinitCanCompleteAnotherOriginalSetterBeforeTheFirstSetterReturns() | Failed | 2 |
| testEveryReferenceInAReplacedArrayCanObserveTheNewOrderedValue() | Failed | 2 |
| testGetterSnapshotKeepsTheOldReferenceAliveUntilItsOwnerReleasesIt() | Passed | 3 |
| testNilSetterReleasesTheLastOptionalReferenceAfterUnlock() | Failed | 2 |
| testNonoptionalReferenceSetterPermitsReentryDuringDeinit() | Failed | 2 |
| testOriginalAccessKeepsItsMutationAndReturnValueSerializedWithTheSetter() | Passed | 1 |
| testReferenceInsideAValueIsReleasedAfterUnlock() | Failed | 2 |
| testSequentialSettersReleaseEachReplacedReferenceAfterUnlock() | Failed | 3 |

Eight actual-deinit witnesses contain eleven release observations. Ten immutable readerReturnedBeforeDeinitEnd:false observations and their exact event indices match the twenty XCTest assertion failures across seven methods. Later successful thread drains do not erase these timeouts. The external snapshot owner test retains its single actual reentry success.

All thirteen drain observations show completed groups, Thread.isFinished for every owned thread and no unfinished names. The original access-order test records the 100 ms nonreturn observation and return value 7; it is not generalized to all possible schedules. The original concurrent API witness records four distinct real thread IDs, 96 reads, all four completed workers and exactly one release of each of 48 original references.

## Closure and disposition

Root independently observed the original reader PID/PGID 75863 absent (ESRCH, empty libproc group). The original GCP launcher and SSH PID/groups were independently absent. Root's small observer does not claim to observe its own absence. The earlier failed R1/R2 reader identities remain unknown; their complete failures are preserved.

The complete qualification verdict is QUALIFIED_ACTUAL_FAILING_BASELINE, with qualifiedMethodCount:10. This is a proposal for Root's original baseline disposition. It is **not** a product acceptance, a candidate execution grant, an App acceptance or a resource release.

Current commitment remains source 160 MiB disk / 256 MiB RAM. The ended baseline Native future-growth forecast was separately retired by Root, while every physical file, cache, archive, lease and ownership record remains preserved.

Candidate product e1d56f2a1474cb486e1acd475670470fe6b7be5a and the identical ten-method fixture remain frozen. Its previously accepted explicit 48 MiB supervisor allowance does not alter the failed baseline measurement. New Native allocation and actual baseline disposition remain separate Root decisions.

Machine-readable qualification: complete-original22-witness-semantic-qualification-r3.json (78,097 bytes, SHA-256 536b4b351e4d77699c6a29c2e55adb787de6b5e79977eb7140126a2e60ca6ec8).
