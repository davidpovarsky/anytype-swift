# R5 proposal: one original prepared-root simulator attempt

**SOURCE ONLY. No R5 admission, Mac action, compiler, native artifact or runtime qualification.**

This is a narrow child of `13aeac6c2fec9690038aecd116b330684e3aadb5`.
The original R4 attempt remains failed. The R5 proposal uses the same original
f466 producer, source884, manifest9b780 and profile8a4, with fresh input/output
directories and the original producer's existing prepared-root branch.

The four changed leaves are this guide, the existing outer controller,
its source-inputs metadata and its non-admitted admission template.
No producer, materializer, wrapper, native source, lock, guard, package,
test, runtime flag or consumer body changes.

## Exact behavior changed

The previous outer gate required the absence of all preparation leaves.
R4 legitimately created those leaves before its resource stop. R5 instead
requires their exact R4 bodies and a separately root-qualified current
inventory, verified by one new read-only helper inside the existing bounded
`before-source` worker. The original 60-second worker limit, shared absolute
deadline, process observation and drain still bound this work.

Only `main` and `verification_worker` change among the 22 original controller
definitions. The 20 other definitions, the a82 guard, all 54 f466 producer
bodies/modes, and all ten native locks remain exact. The original
`checked_artifact` body is unchanged. It still requires one real combined
three-package bind, the original inner success, exact native/source/profile
identity, actual inventory/binary/archive hashes, ZIP membership/CRC, one Go
runtime, original version strings and original ABI checks.

The proposed charged cap changes from 3 GiB to 4 GiB. The separate system
margin remains 4 GiB. Peer growth must be supplied from actual current owner
evidence, and compiler jobs are now exactly 1. No current fit or completed-build
upper bound is asserted.

## Retained actual evidence

| Evidence | Bytes | SHA256 | Meaning |
| --- | ---: | --- | --- |
| R4 original outer result | 178,046 | 88a194baec1685931675d6cd4143cb97a9d6303938b0ee88f1b2bfffcd612de2 | FAIL_RETAINED_NO_RETRY; original resource handback false; final source check absent |
| R4 original producer process | 230,945 | 4dd147999e73d7a09d5a526950177ee9525c01497de224e153494bb60bb616f5 | One producer, exit -15 after 298.098 s; tracked group/descendants drained |
| R4 closed failure custody index | 37,022 | d39e96bb6c5db0965b72abcd484bac8c5928ef5e3fa2deb8f91854518449f1a6 | 41 original files, including all 30 producer-evidence files |
| R4 root failure review | 8,967 | e8534f3ef943af2a71449935d5dcf06e08d6638f2f55438f052c21674d133042 | Confirms resource-stop failure; no Apple artifact qualification |
| Separate original source-after result | 4,629 | e20dc5a4bd259166d869864613c939cdbd6e244681478489871e81a290f921e5 | At 04:39:16, all 5,478 files / 105,966,541 B, two exact Tantivy extras, ten locks and original tools remained unchanged |
| Root preparation observation tool record | 15,285 | 4ad9a06c3c89c4c2c8b7a06c1394806a78d52c5d0671181a5198d60d566c00f8 | At 04:43:17, the 25 prepared-file hashes/modes/UIDs were observed; this is historical metadata, not a fresh R5 admission |

The exact original Mac/GCP paths are in `source-inputs.json`. The separate e20
verification does not rewrite R4's result or its resource handback. The earlier
root source-observer self-exec launcher failure also stays separate; no source
PASS is attributed to that failed launcher.

The historical preparation rows include the 2,033-byte managed-preparation
receipt (`987f64793230ee85c1c0d95e667fb097410c2f6ba07150e39a5013108d8217de`),
the actual 12,851,922-byte gomobile and 8,884,354-byte gobind, the 368-byte
absolute go.work, the original 28,423-byte workspace checksums and the
55,038,316-byte native dependency archive. All 25 current bodies must still
match those observed R4 values. Current GID/nlink, canonical paths and fresh
root qualification are additional requirements, not invented historical data.

## Explicit retained-slice prerequisite

The fixed original root stays:

`/Users/m1/builds/notebook-managed-complete-v1-9b78060c-20261202-r3`.

Before an R5 admission, root must independently qualify the disposition of
the old canonical slice. This controller performs no rename, deletion, cleanup,
archive, copy, materialization or cache reset.

The only proposed retained location is:

`ROOT/slices/simulator-r4-failed`.

It remains inside the fully charged root. The canonical
`ROOT/slices/simulator` must be absent, including no dangling symlink, so the
unchanged f466 producer can create a fresh original phase. Absence alone is
insufficient: the admitted retention mapping must bind the actual original
failure/process/source-after/custody hashes and the exact retained child names.
All 30 producer-evidence files must be present byte-for-byte under the retained
slice; all 11 original controller/intake files must remain at their original
paths. Their original modes, UID/GID and single-link regular-file identity are
checked. No historical receipt is rewritten.

The retained tmp may either stay in that charged directory or be absent only
after a separate root-qualified retirement action whose exact receipt is pinned.
The helper never performs that action. It refuses a missing/changed retained
evidence file, an extra evidence file, a different child inventory, a link or
an unqualified temporary disposition. If root chooses a different preservation
mapping, review a new source change; do not silently move data outside this map.

## Additional unadmitted input shapes

The existing `admission.template.json` now names R5 input/output paths and a
`preparedReuse` object. Its five historical proof pins are exact; the following
two actual pins remain null:

1. `INPUT/reuse-proofs/root-r4-retention-mapping.json`.
2. `INPUT/reuse-proofs/r4-preparation-current-inventory.json`.

The retention mapping is a separate root-owned receipt with:

- `schema: pinkha-r4-prepared-reuse-retention-v1`;
  `state: ROOT_QUALIFIED_R4_RETENTION_MAPPING` only after actual root review.
- Exact `root`, `originalSlice`, `retainedSlice`, `nativeCommit`,
  `sourceManifestSHA256`, `originalFailureSHA256`, `originalProcessSHA256`,
  `sourceAfterSHA256`, and `custodyIndexSHA256`.
- `retainedSliceFullyChargedInRoot: true`,
  `originalFailureRewritten: false`, `nativeArtifactQualified: false`.
- `retainedSliceChildNames`: exact sorted unique observed shallow names,
  1–16 names including `evidence`.
- `temporaryDisposition: RETAINED_INSIDE_CHARGED_ROOT` with
  `temporaryRetirementQualification: null`; or
  `RETIRED_BY_SEPARATE_ROOT_QUALIFIED_ACTION` with the exact file pin at
  `INPUT/reuse-proofs/r4-temporary-retirement-root-review.json`.
  The retained tmp directory must respectively exist or be absent.

The current preparation receipt is root-owned, with:

- `schema: pinkha-r4-prepared-reuse-current-inventory-v1`;
  `state: ROOT_QUALIFIED_R4_PREPARATION_CURRENT_INVENTORY`.
- `uid: 501`, exact `root`, `producerCommit`, `nativeCommit`,
  `sourceManifestSHA256`, `sourceAfterSHA256`,
  `retentionMappingSHA256`, and actual `observedUTC` at most 900 seconds old.
- `files`: exactly the 25 relative paths in
  `source-inputs.r4PreparedReuse.historicalPreparedFiles`.
  Each value has exactly `path, bytes, sha256, mode, uid, gid, nlink`.
  Mode is an integer; GID/nlink come from the fresh actual observation.
  Every path/body/size/mode/UID must also equal its historical R4 pin,
  nlink must be 1, and no symlink or noncanonical path is accepted.

The helper verifies the closed original copied tool set, including the
complete Go wrapper, rather than accepting a caller-selected tool collection.
The original managed-preparation manifest and exact two binding-tool hashes
must agree with the current files. The absolute original four-module go.work
text and dependency archive are checked again. The workspace sum is pinned
and remains the original qualified sum in the observed R4 body.

These are future input contracts, not fabricated receipts. The template stays
`UNADMITTED_SOURCE_TEMPLATE`; deadline, current ownership/capacity/RSS/peer
fields, current preparation and retention qualification remain unfilled.
Root must preserve its original shared maintenance-lock coordination as well
as the unchanged cooperating cache EX and original producer EX locks.

## Resource limit and remaining uncertainty

R4 stopped during the original bind. Its post-drain charged observation was
3,246,260,224 B including the unchanged 16 MiB receipt reserve, 25,034,752 B over
the 3 GiB cap. This incomplete observation cannot establish a completed884 peak.
The proposed 4 GiB stop cap is an explicit reviewed allowance, not a guarantee
that the next original attempt will finish.

The budget still charges the entire ROOT, new INPUT and new OUTPUT at entry,
including every retained failed slice byte. It then includes observed growth
of the same original Go/module caches. Cache bodies are not reset and no bytes
are moved outside the budget. Reuse does not prove a hit ratio or a complete
warm build. The original module graph, readonly/offline/checksum checks and
source verifications run again through f466.

The unchanged initial reservation and continuing limits are:

```text
free >= 4 GiB + actual peer growth + max(0, 4 GiB - initial charged allocation)
charged allocation/growth + 16 MiB <= 4 GiB
free during work >= 4 GiB + actual peer growth + 16 MiB
```

If separately authorized retirement removes T bytes from fully charged ROOT,
free space rises by T and the remaining part of the fixed cap also rises by T.
That removal prevents duplicate temporary work and increases useful growth
room, but alone it does not reduce this initial admission deficit. A fresh
capacity check and current peer ownership are still mandatory.

At the separate 04:39 source check, ROOT allocated 1,772,736,512 B, the failed tmp
1,285,173,248 B, and the original build cache 1,454,125,056 B. Free space was only
4,523,741,184 B. This is historical, already insufficient for the system margin
plus the prior 2 GiB example peer forecast; no current fit is claimed. The later
04:43 preparation observation remains separate and is not a capacity admission.

The original5807 completed simulator receipt records a 361,241,760-byte binary
and a 101,557,282-byte ZIP. The original finishing route can retain the direct
archive, framework binary and ZIP, roughly 824,040,802 bytes at those historical
sizes before auxiliary files. Those old source/artifact figures explain why
bind completion is not the last disk requirement; they are not a latest884 peak
or a reason to weaken the final artifact gate.

The same original full simulator phase remains indivisible at this public CLI:
prepared verification, actual graph/checksum validation, one combined bind,
repack, platform/symbol/runtime checks, Swift ABI typecheck and archive.
No new prepare-only or resume CLI is introduced.

## Unchanged terminal and later gates

One original producer and two read-only verification roles are required.
The 3,600-second absolute dispatch, proposed 3,000-second work, shared
125-second drain/postflight reserve, 60-second verification windows and final
15-second receipt reserve remain unchanged. Exact PID/UID/start ownership,
signed foreign-UID parsing, descendant retention, RSS/memory checks,
no-foreign-signal rule and both original EX locks are unchanged.

On any refusal or timeout, the original failure is retained. There is no
automatic second attempt or cap extension. Success remains build-only:
`PASS_NATIVE_SLICE_BUILT_NOT_RUNTIME_ACCEPTED`, followed by a separate
root artifact qualification. All six actual capability declarations remain
unchanged. The matching Lib, runtime/ABI acceptance and the separate a15/2985
resolver, original renderer build and two never-run UIKit selectors remain
separate future gates.

Only static AST, exact body/mode/lock comparisons and Git closure checks are
performed in this source task. No controller/module import, test, toolchain,
producer, Mac/Windows call, artifact offload or cleanup is performed.

---

# Retained R1–R4 source history

The following earlier sections are preserved as historical source documentation.
Their fresh-first-attempt and 3 GiB R4 statements do not replace the explicit
R5 prepared-reuse contract above.

# One bounded original managed-complete simulator producer

Status: **SOURCE ONLY / NOT ADMITTED / NOT BUILT**. The source controller succeeds
blocked c1f582340c0b35def6c4b7a201706cf7602a1fc8; the unchanged original producer is
e8b5aa329b59c3d97a04b3cc080c627f6a293356. This directory adds only an outer control
boundary; the original materializers, producer, generated Go bridge, compiler,
module graph, source profiles and product test sources are unchanged.

## Exact first phase

This controller accepts only the first iOS arm64 Simulator slice from native
884f17a5450f3d2a384a9572fafb6a0f2a36ad61, full manifest
9b78060cf3e5ff4163716e17838fbd6af6d7e03840295f0c5c4016f129ab9e3f,
profile 8a4ccc44cecbe0feb25186421b3adcad6785b7ad7dc720a37b580bc5a026c8ba,
selector verified-unified-managed-complete-v1. The consumer source 9980 is a
separate source-only intake. No old Lib can be relabelled.

The 54 original producer files are pinned in source-inputs.json. The actual
entrypoint is build_managed_complete_apple.py (15515790...), which calls the
original parameterized build_managed_network_apple.py (392f159a...) once. The
original one combined bind, three packages, nine tags, four native module roots,
764-module MVS, ten native locks, checksum verification, full source checks,
Mach-O/platform checks, one-runtime symbols and seven/eight-input Swift ABI
typecheck remain that original producer's responsibility.

The proposed source and input paths come from the sealed next-phase plan.
Source derivation 5807 → 2d → 884 is a **separate prerequisite**. This controller
never calls a materializer main or reconstructs source. It requires the actual
materialization receipt and the fully verified fresh 884 tree already in place.
The retained plan's derivation accounts for210,656,730 logical source bytes;
that source custody, the54 producer files,764-module graph and10 locks remain
prerequisites, regardless of the shorter outer dispatch window.
It refuses a prior phase, preparation, tools, workspace or go-state directory.
No retry, later device slice, macOS slice, test, SDK, network, UI, archive or
cleanup follows automatically.

The retained next-phase plan is historical source evidence. Its6,300-second
wrapper proposal is superseded by this controller's actual at-most3,600-second
shared deadline. Its separate c629/R17 renderer route is also superseded by the
root-coordinated single latest44003/complete-seam renderer build after the884
Lib is qualified, with DATA8 selected once. That later route is not dispatched
or admitted by this simulator producer and supplies no current UI credit.

## Invocation and root prerequisites

The sole future command is:

```sh
/opt/homebrew/bin/python3.12 \
  /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/managed-complete-884-producer-input-r1/controller/Tools/ManagedDocuments/ProductNative/CompleteRunner/run_managed_complete.py \
  --admission /Users/m1/validation/pinkha-managed-p1-a1076ca/pro02-native-editor/managed-complete-884-producer-input-r1/root-admission.json \
  --admission-sha256 EXACT_ACTUAL_ROOT_ADMISSION_SHA256
```

The template is deliberately unfilled and refuses invocation. Root must supply
actual file pins, current normal-m1/Darwin identity, source materialization,
toolchain executable, capacity, cache-owner reconciliation, peer allowance,
and absolute deadline after source review. No current capacity or approval is
asserted by these files. The source-only packet does not create Mac paths.

The future current-inventory JSON has schema
pinkha-managed-complete-current-inventory-v1, uid501, actual hostname, observedUTC,
sourceManifestSHA256, the exact admission paths, producerRootIdle:true and the
same remainingPeerGrowthBytes. Its named receipt must be at most15minutes old;
the controller independently measures current disk at launch and during work.

The separate cache-ownership JSON must identify both original Go caches,
state ROOT_RECONCILED_EXCLUSIVE_MUTABLE_CACHE_USE, the admitted deadline,
an actual coordinationReference and existing cooperatingOwnerLock at
BASE/managed-complete-go-cache.lock. Root must reconcile all writers before
issuing it. The additional flock coordinates cooperating PRO02 owners only;
it does not claim to lock out uncoordinated programs or infer authority from a
shared cache's path. The original root/producer-simulator.lock is also held.
Both locks remain held through drainage, source/artifact checks and terminal
receipt. Cache sources, original archives and retained products are never
deleted or reset.

## Fixed budget and clock

- Single allocation:3GiB, including the *full* initial new producer root,
  input and evidence directories, plus observed retained Go/module cache growth.
  Nested paths are deduplicated. A deletion elsewhere cannot reset the baseline.
- System floor:4GiB plus a separately supplied current remaining-peer allowance.
  The original16MiB pending-receipt reserve and8MiB individual JSON bound remain.
- Jobs:1 by proposal, at most2. Original GOMAXPROCS follows jobs and GOMEMLIMIT
  remains2GiB. The declared2GiB memory forecast is not measured aggregate RSS.
  Root must independently admit a separate aggregate owned-RSS ceiling. Current
  memory/swap are observed; a breached RSS/disk guard stops only owned work.
- Root dispatch and absolute invocation deadline:at most3600seconds total,
  including125seconds reserved for owned drain/postflight. Proposed producer work
  maximum is3000seconds. One monotonic deadline is derived at invocation start
  and shared by all roles; no worker receives a fresh125-second allowance.
  Prelaunch observations do not consume a command's nominal clock; its actual
  timeout is clipped to that same remaining absolute deadline.
- Each read-only verification worker has a maximum60-second work window, further
  clipped to the shared deadline. Cleanup is at most30seconds including identity
  snapshots and both TERM/KILL passes. The final15seconds are held for bounded
  terminal receipts and releasing the held locks. A late worker is refused
  before Popen; insufficient time does not permit abbreviated verification.
- The original inner command limits remain unchanged, including bind3600s.
  The outer bound may stop that command earlier. This is a real retained
  failure, never an automatic increase or repeat. The6300-second planning
  proposal is **not** sent to a3600-second Sentinel API.

Resource observations run every10seconds during the original invocation.
Measurement errors and violations survive post-drain failures in the process
receipt. No raw environment, authentication header, key, credential, runtime
configuration or database is copied into a public packet. The actual child
receives a closed local-toolchain/checksum environment; its compiler logs and
evidence remain private until separately reviewed for publication.

## Original ownership and drainage

The exact donor is the reviewed R17 controller at79289a9f65c3007e72fabc9c85c9cf982caf798b.
The first c1 controller copied its class but did not bound the accumulated
per-descendant snapshots or final verification tail. Independent review
c722f5e7e76f4473b7a467b58a2ff95010e677edfbf25ee58eb8e3bccef222b5 retained
that source blocker as CR-ABSOLUTE-DRAIN-DEADLINE. c1 and its packet remain intact.

This successor retains the original PID/UID/start identity predicates, parent
chain ownership, reparenting rules and signal targets. It threads the shared
deadline through observations, every identity loop, each final pre-signal
snapshot and the TERM20/KILL10 passes. Each ps timeout is the smaller of five
seconds and its remaining pass budget. Expiry returns retained identities,
origins, actions and prior observations with unresolved ownership and
resourceHandbackEligible:false; it starts no extra confirming scan.

The disk helper keeps the single allocation baseline. Its du observation and
the memory/swap/RSS observations each consume the remaining shared tail budget;
their nominal12/5/5/5-second limits cannot be stacked beyond that deadline.
Observation errors are retained, and later observations are not launched after
exhaustion. A failed observation cannot become a successful resource handback.

Each of the three separately counted roles starts one owned session and keeps
observed PID+UID+start identities. The single producer invocation
discovers parent chains, remembers known descendants across new sessions and
reparenting, and retains the original TERM20/KILL10 sequence. It never selects
foreign processes by name, shared-cache path, or PID alone. The receipt names
the exact limitation: original session and directly observed descendant chains.
An unavailable identity or unresolved remaining member is failure and requires
root reconciliation; it cannot be converted into successful handback.

TERM/INT/HUP/ALRM only set a one-shot cancellation mark. The first signal disarms
an inherited alarm; later signals do not raise inside the helper/drain.
Cancellation is checked after the helper returns and again before terminal
success. The command and phase clocks remain separate. All final observations
remain under the shared absolute deadline. A forced external SIGKILL cannot
supply a clean-drain receipt and is never treated as success.

## Read-only verification and receipt boundary

The unchanged original full source verifier has no deadline parameter. It now
runs in two narrowly defined read-only worker roles in this same controller:
before-source, and postflight source/artifact verification. Both are observed
and drained through the same guard and the same invocation deadline. Workers
never invoke a materializer main, compiler, producer, SDK or runtime. A worker's
partial output or unsuccessful exit is not verification authority.

The producer counter can become one only for the original producer role; the
two verification workers have a separate counter, process receipts and source
proofs. All three roles must complete and drain before build-only success.
There is no unconditional full-source scan in finally. On failure, missing
postflight verification stays explicitly unverified, all available role errors
and original producer evidence remain, and successful handback is refused.

The outer receipt retains exact admission, source/profile/lock/tool hashes,
command, process identities and resources, inner receipt pin, full actual
framework inventory, archive bytes/hash/closed members/CRC, native binary hash,
full Heart/ANY versions and terminal drain. Original inner logs and receipts
remain intact after failure. No prior attempt is overwritten.

PASS_NATIVE_SLICE_BUILT_NOT_RUNTIME_ACCEPTED requires actual producer exit0,
one bind, exact original inner success, unmodified source/tools, all observed
owned processes gone and postflight budget checks. It is a build result only.
Root artifact qualification remains null until independent actual review.
Embedded runtime, managed network policy, renderer, UI, physical devices and
three-app acceptance remain separate gates.

## Verification in this source task

The selected changed-risk source gate is four new mocked deadline methods plus
the directly affected existing disk-budget method. They cover200 detached
identities under a shared snapshot deadline, a complete TERM/KILL time window,
resource observations after du exhausts its budget, and three distinct role
counts with late-worker refusal. The existing budget fixture now derives its
future deadline from its actual test clock. Four unchanged c1 test methods are
not selected again. No test imports the controller or original materializer.
These checks do not launch a process family, compiler, SDK or Mac action and
cannot qualify actual Apple drainage or verifier-worker behavior on that host.

All execution and staging remain the root owner's responsibility after
independent source review. Preserve the original failed sparse preparation
receipt; its correction materializes only original e8b5 index files.

## Actual Darwin signed UID correction (R2 source)

The first actual R1 controller run, job733643, invoked one read-only source
verification worker and zero producers. That worker emitted the original full
source PASS. The outer guard failed before producer launch because macOS ps
reported an unrelated distnoted process with UID -2 and the lexer required every
identity field to be unsigned. Original result d5f62947 remains FAIL_RETAINED_NO_RETRY
with unresolved original drain; the separate later root observation 55df9863
finds both exact PIDs, their parent/group rows absent and the owned cache lock free.
It does not rewrite the original result or accept a native artifact.

This child changes only UID token parsing to allow a single leading minus. PID,
PPID and PGID parsing remains unsigned. OwnedBuildProcesses, process_identity,
UID501 ownership, start-time checks, signaling, descendant retention, absolute
deadlines and resource budgets are byte-identical. One new mocked method covers
the observed unrelated negative UID, malformed tokens, and negative UID rejection
inside the owned group or descendant chain. Prior passing methods are not rerun.

A fresh input-r2/output-r2 slot preserves the actual failed R1 files. The original
producer entrypoint is copied byte-for-byte to the new input slot; every argument
after that entry path, native source/root, caches, toolchain, 54 producer files,
764-module graph and ten locks are unchanged. The admission template remains
unadmitted. Independent source review and a fresh actual capacity admission are
required before one actual invocation. This correction grants no runtime, UI,
release or real-user-data authority.

## Exact original init helper successor (fresh R3)

Actual R2 invoked the original producer once and stopped at gomobile init.
Its original pinned tool installation passed, but upstream init asks for
gobind@latest and the closed offline policy correctly refused the lookup.
The original R2 outer/inner failures remain unchanged, with source-after checks
and owned-process drainage retained; no combined native library bind occurred.

The separately sealed producer-source successor changes only the downstream
generated-module Go wrapper and complete wrapper pin for this exact original
init helper call. The original producer entry/engine and native source remain
unchanged. The closed helper performs a real workspace-selected Go install,
with frozen graph/checksums, exact source/workspace/destination and offline,
readonly, local-toolchain policy. It does not skip init or claim its intent
record is success. The existing generated-bridge path is otherwise unchanged.

This outer child changes only four module constants and their source/admission
pins, plus this explanation. Fresh input-r3/output-r3/native-root-r3 preserve
all R1/R2 evidence. The initial source may be copied from the already verified
original native rows, with a new truthful copy receipt and full original
body/size/mode verification; dependency extras are not copied as native source.
No source materializer or passing product test is replayed merely for staging.
All process ownership,18 guard definitions,22 outer function bodies, budgets
and deadlines remain unchanged. Current capacity and root admission are still
required; there is no execution, public activation or runtime authority here.


## Bounded growth forecast successor (fresh R4 input; original R3 source)

This source-only child preserves the exact f466 producer, source884, manifest
9b780, profile8a4 and a82 owned-process/resource guard. It changes four outer
module constants: input/output use fresh R4 evidence paths; the total charged
allocation is 3 GiB and the separate system margin is 4 GiB. The original R3
source root remains exact and is not copied or materialized again. All 22
outer function bodies and both existing lock mechanisms remain byte-identical.
The R3 capacity refusal and every R1/R2 failure remain historical facts.

### Why the figures change

The actual original 5807 simulator receipt records a 2.5 GiB estimated phase
addition plus a separate 2 GiB free-space admission margin. Their 4.5 GiB sum
is a minimum-free-space test, not a 4.5 GiB owned-growth measurement. The early
complete-source plan treated that sum as work and then added a further 0.5 GiB
staging allowance alongside the 10 GiB outer floor. This successor separates
those categories: 2.5 GiB original estimated growth plus 0.5 GiB for charged
source/input/evidence and forecast headroom gives a 3 GiB total charged cap.

Root's separate 4 GiB OS margin is twice the original producer's 2 GiB minimum.
It is a planning allowance, not a newly measured OS peak. Peer growth is separate
again: the current planning example uses 2 GiB, but the unadmitted template leaves
the actual peer number null. Only root's fresh owner reconciliation may fill it.
The prior precompiled-only policy does not supply this producer's budget.

The unchanged preflight equation is:

    free >= 4 GiB + actual remaining peer growth
            + max(0, 3 GiB - current already charged allocation)

At the historical 121,380,864-byte initial charge and a 2 GiB peer forecast, this
is exactly 9,542,295,552 bytes. This example is not a current free-space reading.
The full current root, new input and evidence remain charged; only growth of
the original Go and module caches is added. Do not add the copied 105,966,541
source bytes again. The unchanged guard also keeps its 16 MiB receipt reserve
inside the cap and above the system/peer floor.

Historical 5807 evidence shows a 1,246,257,152-byte whole-filesystem free-space
decrease, a 361,241,760-byte library, a 101,557,282-byte ZIP and a 229.797-second
bind. That filesystem delta is not owned peak temporary/cache growth and cannot
qualify the latest884 artifact or guarantee completion inside this forecast.
A cap crossing stops only the owned attempt and retains its failure; there is
no automatic increase, retry, cache reset, deletion or foreign retirement.

### One smallest existing producer phase

The original CLI selects simulator or device and already runs one simulator
slice here. It has no prepare-only option. Its same-manifest prepared-root branch
is for a later independently admitted slice and does not provide a smaller
public phase for this attempt. The outer still requires a fresh absent simulator
slice and no preparation/tools/workspace/go-state/dependency archive. It reuses
only the pinned toolchain, original dependency archive and existing Go/module
caches after current root-owned custody checks. All three packages still enter
one original gomobile bind and one Go runtime.

Jobs remain 1 in the template (maximum 2 in the unchanged control), GOMEMLIMIT
remains 2 GiB, and root must supply the actual aggregate owned-RSS ceiling and
fresh memory/swap evidence. The 3,600-second dispatch, 3,000-second work, shared
125-second drain and 15-second final-receipt reserve are unchanged. The absolute
deadline, UID501 identity, signed foreign-UID parsing, process ancestry, source
and lock fences, postflight verification and no-foreign-signal rules are exact.

The template now pins this child runner and its exact unchanged guard/source
metadata, but remains UNADMITTED_SOURCE_TEMPLATE with null deadline, current
inventory, peer allocation, RSS limit and artifact qualification. No producer,
compiler, runtime, UIKit test, resolver, generator or Mac call was performed.

### Later UIKit graph remains a separate admission

The existing70b/c482/faca512 source and two never-run selectors remain immutable.
Root plans to review a separate Kit96 declaration/lock successor before selecting
the first combined UIKit build. This native producer does not select or rewrite
that Swift graph. Its actual qualified884 Lib pin remains unavailable until the
original simulator producer and root artifact review succeed.
