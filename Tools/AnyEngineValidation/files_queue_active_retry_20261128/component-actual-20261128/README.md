# Actual queue retry component evidence

The exact original queue reproduces the active-retry bug, and the reviewed candidate passes all ten selected component tests. This evidence is from one closed run of controller4, `job_734d6e7b9b41`, on 28 November 2026, 15:33:38.349050–15:35:59.058912 UTC (140.71 seconds). It qualifies the isolated queue source package only.

## What the run establishes

The baseline uses the complete original `queue.go`, the unchanged original test file, and the same new test file used for the candidate. Its one selected negative control acknowledges a retry while the first attempt is blocked, then releases that attempt with `ErrLimited`. The original queue fails that control: the retained database row records `Attempts:1`, `Limited:true`, the storage-limit error, and `NextAt:2026-11-28 15:44:44 +0000 UTC`. The failure and exit code 1 are preserved.

The candidate passes these six new controls:

- `TestQueueKickDuringLimitedAttemptKeepsRetryDue`
- `TestQueueEnqueueDuringFailureKeepsRetryDue`
- `TestQueueActiveRetryRequestsCoalesce`
- `TestQueueRemovedAttemptCannotSettleReplacement`
- `TestQueueAcknowledgedRetrySurvivesReopen`
- `TestQueueRetryDuringSuccessCompletesOnce`

It also passes these four affected original controls:

- `TestQueueBackoffAndManualKick`
- `TestQueueLimited`
- `TestQueueRemoveCancelsRunningJob`
- `TestQueueRunnerNilAfterJobContextEndedKeepsJob`

There are ten candidate starts, ten passes, zero failures, and zero skips. The ten other original methods are excluded from execution. Both actual generated `_testmain.go` files bind all twenty compiled test names to their real callbacks. The build records retain the queue compile command, generated test-main compile command, and one original import configuration for each role.

| Owned command | Actual exit | Qualification |
| --- | ---: | --- |
| Original source build | 0 | Exact original queue and complete declared test sources |
| Original negative control | 1 | Exact intended persisted-state failure; failure retained |
| Candidate source build | 0 | Exact reviewed queue and identical test sources |
| Candidate ten controls | 0 | Six new plus four affected original methods pass |

All four process groups are positively absent. No signal, forced cleanup, stop reason, or cleanup error occurred.

## Qualification records

Read [the qualified controller stdout](actual/qualified-stdout.json) together with [Root's independent composite qualification](actual/root-composite-qualification.json). They join the actual command results, source audits, retained evidence, and final resource checks.

The original [primary receipt](actual/result.json) remains `PROVISIONAL_NO_ACCEPTANCE`. The original [terminal candidate](actual/terminal-candidate.json) remains `QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE`, with `terminalReceiptQualified:false`. These statuses are intentional: acceptance requires the exact successful stdout and independent composite, both retained here. No raw receipt has been rewritten to say PASS.

[The publication join](QUALIFICATION_JOIN.json) records the exact selection and evidence correspondence. [The raw handoff](ROOT_HANDOFF.json) supplies all original blob identities. [FILES.json](FILES.json) binds every other new file's complete byte count, SHA-256 and Git blob identity.

## Source and process boundaries

The source carrier remains commit `bdc80e1ef8c4715ee215ebe48d9bb6502478fbe1`. This evidence adds no production or test edits. The complete original test file is unchanged. The existing native64 source maps, all prior source/inverse/adoption records, and the earlier metadata-only milestone remain byte-for-byte intact.

Only [controller4](controls/executed-controller4.py) ran. Controllers 1–3 are retained as unrun source predecessors. Their narrow corrections address the child's inherited file-size hard limit, flag-only CPU signal handling during owned finalization, and explicit retention of both compile import configurations. The fixed [build wrapper](controls/queue_build_readonly.py) and the source peers are retained without edits.

The two builds used child-private read-only mounts for the original module root, toolchain and warm cache, with fresh phase cache output in the owned RAM namespace. The parent namespace was unchanged. The exact 1,820 source/tool file manifest (89,923,332 source bytes) was checked before and after; the existing three system compiler executable access-time exception remains explicit. All ten staged inputs, five controls and both resulting binaries joined their declared hashes. Go owns dependency cache selection; the evidence does not independently qualify every warm-cache artifact or claim a general filesystem sandbox.

## Retained physical artifacts

Root's [read-only retained-output observation](actual/root-retained-observation.json) inventories all 41 original files, 11 directories and 31,286,987 logical file bytes under:

`/var/lib/pinkha-w1-files-queue-component-20261128-attempt1`

The two complete compiler logs, both test binaries, four import-configuration copies, source-input manifest and remaining original controls stay at their exact Oracle locations. Their full sizes and hashes are in the observation and composite. This Git evidence packet does not transfer or regenerate those large artifacts.

The original source-input manifest is:

`/var/lib/pinkha-w1-files-queue-component-20261128-inputs1/source-inputs.json`

It is 1,142,387 bytes, SHA-256 `44e569defe3fc7e96efc3fbdc22778147484e4fdf3547d809bc43a7ab3785192`.

At final qualification, owned ROOT output was 31,440,896 allocated bytes, owned RAM output was 659,496,960 bytes, and the peak sampled group RSS was 298,045,440 bytes. These are observations from this closed run, not claims about current free capacity.

## What remains open

The tests use a real temporary AnyStore database and a controlled fake Runner. The reopen control proves an orderly database close/reopen; it is not abrupt process-crash testing. This run starts no retained Alice account or native engine and requests no external network operation.

It does not establish a current cloud quota, a quota grant, successful completion of the retained pending uploads, cloud partial-transfer resume, native64/ABI acceptance, or App acceptance. The queue change preserves quota refusal classification and normal settled backoff; it does not impose a retry-count cap or convert quota refusal into success. All native/Files admission guards remain unchanged.

No deletion, relocation or RAM intermediate cleanup is included. Any later disposal requires its own exact ownership, completed-workload and retained-evidence admission.
