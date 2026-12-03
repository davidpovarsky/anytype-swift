# Finite root maintenance SH holder

This is a separate root control for the existing native preparation sequence. It
opens the **existing** `/Users/m1/caches/.scaleway-cache-maintenance.lock` read-only,
checks its freshly admitted device/inode/owner/mode, and holds an independent
non-inheritable shared flock for one finite attempt. It does not invoke an
observer, qualifier, preparer, dispatcher, producer, compiler, or native test.
It creates no mac-storage lease and does not change the daemon or its APIs.

The original source-witness base is `8d52ed39350a5eb31d3a033e29d650b3806d55c1`;
the direct corrective parent is `f10b240999492a93c97f77d7bd6915db8a86445c`. The
original R3 controls are source witnesses, not reusable actual R3 inputs. Their consumed
paths and expired observations remain consumed/expired. This folder adds no R4
alias and makes no changes to product, consumer, original control, lock, or
producer bodies.

## Admission and finite limits

All templates are **NON-ADMITTED**. Root must review the source and independent
review, then fill genuine current source, capacity, peer, and exact legacy lock
evidence. Root alone may stage and run this control. No Mac execution is implied
by the Linux synthetic test evidence.

The sole future CLI is:

```text
<original pinned normal-m1 Python> -B /exact/reviewed/reserve_maintenance.py /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/maintenance-reservation-input-rN/admission.json
```

The controller fixes Darwin UID 501/GID 20, the original evidence root, and the
legacy lock path. It has no option to choose another lock, UID, native root,
cache, phase executor, or resource policy. The input directory must be a fresh
root-owned mode-0700 directory, and its admission must be mode 0600. `rN` is a
new, explicit one-use run identity; the corresponding output directory must not
exist. Reusing or erasing a prior output is not supported.

Root chooses **one absolute expiry**, at most 300 seconds after issuance, no
later than the original root deadline. Acquisition is nonblocking polling only
within the root-selected deadline, capped at 20 seconds after issuance. The
holder reserves the last three seconds for its final record and closes the SH
before that reserve. There is no renewal, extension, reacquisition after
failure, retry job, or wait for improved capacity. If an existing genuine
inventory is supplied, the expiry must also be no later than its original
`observedUTC + 900 seconds`. When acquisition precedes a new observation, that
field is null; it grants no inventory freshness. The original qualifier,
preparer, and dispatcher still enforce their own actual clocks and one-use
barriers.

The UTC expiry is mapped from one paired entry UTC/monotonic anchor, sampled
before input/proof reads within a bounded one-second bracket. Admission
validation uses that same UTC sample. Explicit entry-monotonic caps of 300
seconds for holding and 20 seconds for acquisition still apply; elapsed proof
reading consumes both windows, and an expired acquisition refuses before the
identity/lock path. A backwards wall-clock change between validation and main
cannot renew either cap; an observed forwards change can only end it sooner. SIGINT,
SIGTERM, SIGHUP, capacity refusal, input/inode failure, and expiry all release
this process's independent descriptor. The controller does not signal any
other PID. An expiry alarm backs up the cooperative checks. Local filesystem
or kernel calls are not promised to be preemptible; root must retain a finite
outer job bound and inspect its real external terminal. No child is spawned,
so the holder cannot leave its descriptor with a descendant. An uncatchable
process death lets the kernel close this independent descriptor.

## Capacity remains the original policy

The holder requires these fixed original operands:

```text
incrementalDiskBytes = 4 GiB
systemMarginBytes = 4 GiB
remainingPeerGrowthBytes = 2 GiB (unchanged original R5 operand)
initialChargedROOTAndInputBytes + 16 MiB <= 4 GiB
requiredFree = 4 GiB + actualRemainingPeerGrowth
             + max(16 MiB, 4 GiB - initialChargedROOTAndInputBytes)
```

The separately reconciled peer forecast must fit that unchanged 2 GiB operand;
it is not inferred from process absence. An active owner's 2.5 GiB forecast
therefore cannot receive this holder grant without genuine remaining-growth or
window reconciliation. The holder does not round it down or widen the original
producer policy. Capacity operands and admission must be at most 30 seconds old
at entry and have exact pinned original root/peer evidence. Parsed evidence
contents must match the admitted source/lock/deadline, exact ROOT+input
allocation sum, required and observed free space, the original peer schema,
peer observation time and coordination reference. A bounded root window review
joins actual owner evidence and accounts known growth plus the remaining
uncertainty allowance within 2 GiB. Its genuine observation time is retained.
Changing only an admission timestamp cannot renew either original proof.

The root admission caller must actually finish static staging, verify fresh
holder-output absence, and check the three unchanged original launch barriers
(R5 output, root-dispatch, canonical simulator slice) before issuing the
preflight proof. The holder validates that proof and its freshness and also
requires its output to be absent. It does not replace the original callers'
live launch-barrier checks. The root preflight template is an unobserved DATA
shape; it must never be filled by restamping historical observations. The
holder reads only its evidence files, its own identity, the legacy lock, and
`statvfs` for the original evidence volume. It does not enumerate or hash ROOT,
Go/module caches, or other owners' artifacts. It does not run ps, lsof, du, or
any subprocess.

Free space must fit before acquisition, immediately after acquisition, at
two-second intervals while held, and for each phase acknowledgement. This
fixed-operand check is deliberately a hold-only guard. It does not replace
the original dispatcher's current full accounting, memory/process census,
source checks, cache/producer EX locks, deadlines, or artifact checks. The
holder's complete record bodies are capped at 2 MiB (within the unchanged
16 MiB receipt reserve); all other workload accounting remains original.

A shared maintenance flock excludes cooperating maintenance EX only. It does
not reserve disk or memory, prove foreign-owner absence, or exclude other SH
users or independent writers.

## Real identity and fresh phase acknowledgement

Before acquiring a lock, the Darwin path reads **only its own PID** with
`proc_pidinfo(PROC_PIDTBSDINFO)`. It requires exactly 136 returned bytes and the
published 120-byte start-time offset, verifies its PID/UID, and retains integer
kernel start seconds/microseconds. This is not a `ps lstart` timezone inference.
Apple publishes this libproc ABI but labels these interfaces subject to change;
an unavailable symbol, unsupported layout, or short result refuses before SH.
The Darwin call has **NOT RUN** in the source-only Linux tests. There is no
substitute identity fallback.

`ready.json` binds the exact admission and source SHA, PID/UID/kernel start,
lock identity, descriptor number, non-inheritance, real acquisition UTC,
capacity, and fixed expiry. Its `ready.commit` marker is created only after the
complete JSON has been fsynced and read back. READY alone is not evidence that
the holder is still alive.

Before each of the four original root phases, publish the corresponding
`phase-NN-<phase>.json` from `phase-request.template.json`, then create its
**empty** mode-0600 `.commit` marker with O_EXCL. Fill the current READY hash and
holder identity, a new 64-hex nonce, and a genuine issuance/expiry window of at
most 15 seconds. The fixed order is observer, qualifier, preparer, dispatcher.
The holder reads a request only after its commit marker exists, refuses stale,
reused-nonce, out-of-order, changed, or other-generation requests, checks its
same open descriptor and capacity, and writes a fresh committed acknowledgement.

Root must join that exact request/nonce/READY/identity/lock/expiry and confirm
the real holder job remains running before its next phase. Read the ack only
after `ack-phase-NN-<phase>.commit` exists and before the request expiry. The ack
proves the holder was executing at its recorded instant, not future liveness.
All original child admission/lock/identity checks remain mandatory; an ack
explicitly says `phaseAdmissionGranted: false` and `phaseExecuted: false`.
Each request is immutable once its marker exists. Incomplete, uncommitted
incoming requests cannot be mistaken for phase authority.

## Explicit root release; no automatic handoff claim

This initial implementation deliberately chooses the design's **explicit
root-reviewed release** option. It does not inspect a foreign PID/FD or infer
handoff from `root-dispatch.json`. That record precedes exec and cannot by
itself establish the dispatcher's current lifetime. Automatic handoff would
need the exact original dispatcher record, current PID/start, and its own
same-inode SH descriptor, under a separately reviewed reliable observation.
Timed-out ps/lsof output is insufficient. No such automatic path is included.

On a failed/refused/abandoned phase, root must promptly publish the bounded
release review and request, or cancel the actual holder job if it cannot do
so. Do not leave a reservation waiting for capacity. For normal release, write
`root-release-review.json` from its template, binding the actual READY hash,
same holder identity, reason and real issue time; then write
`release-request.json` with its exact pin and publish the empty
`release-request.commit` marker. These are separate private O_EXCL files; no
existing admission, READY, or original phase receipt is overwritten.

Root may independently review a native handoff before choosing explicit
release, but the holder does not certify it. Every holder result retains
`nativeHandoffVerified: false`, `producerInvocations: 0`, and no native
acceptance. An exit 0 means only that a matching explicit root release was
processed. The original native owner, if actually entered, retains its own
unchanged SH/exec lifetime, deadline, and owned-process drain. A phase failure
remains a phase failure even when releasing the holder succeeds.

The result is written after this process's descriptor closes. Root must join
the committed result to the actual external terminal; a final file alone
cannot establish service termination. Signals after the committed final
snapshot cannot be retroactively inserted into that immutable file. The
external terminal remains authoritative for that boundary. Failure evidence
and all per-run records are retained; this controller removes nothing.

## Focused verification and retained boundaries

The test file exercises real advisory flocks on synthetic Linux temporary
files: independent SH coexistence and EX exclusion, non-inheritance, matching
nonce acknowledgement/release, capacity failure before/after acquisition and
while held, finite waiting behind another EX owner, expiry despite backwards
wall-clock change, pathname/inode replacement, cancellation, and rejected
other-generation/uncommitted messages. It does not run the Darwin CLI, query
the Mac, invoke native/product tests, or grant admission.

The source packet records exact original design and source witness pins. All
parent Git entries outside these new Tools leaves remain byte/mode exact.
There is no original control rewrite, future actual holder pin, actual
capacity claim, fresh native inventory, runtime result, or publication in this
checkpoint.

The frozen `f10b240999492a93c97f77d7bd6915db8a86445c` candidate is retained with
the independent split-clock finding. This narrow successor corrects only that
main/validation anchor and the associated source pins. One new synthetic method
checks a backwards step during proof reads and proof-time exhaustion of the
acquisition cap. The nine earlier focused methods are reused without rerun;
the original lock, phase, capacity, explicit-release and receipt bodies remain
byte-exact. No Darwin runtime or holder admission is established by this test.

Primary references for source review:

- Apple flock semantics: https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/flock.2.html
- Apple published `proc_bsdinfo`/PROC_PIDTBSDINFO layout: https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/proc_info.h
- Apple libproc function signature and ABI caveat: https://github.com/apple-oss-distributions/xnu/blob/main/libsyscall/wrappers/libproc/libproc.h
- Python 3.12 descriptor inheritance: https://docs.python.org/3.12/library/os.html#inheritance-of-file-descriptors
