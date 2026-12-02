# One bounded original managed-complete simulator producer

Status: **SOURCE ONLY / NOT ADMITTED / NOT BUILT**. Parent producer is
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
never calls a materializer or reconstructs source. It requires the actual
materialization receipt and the fully verified fresh 884 tree already in place.
It refuses a prior phase, preparation, tools, workspace or go-state directory.
No retry, later device slice, macOS slice, test, SDK, network, UI, archive or
cleanup follows automatically.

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

- Single allocation:5GiB, including the *full* initial new producer root,
  input and evidence directories, plus observed retained Go/module cache growth.
  Nested paths are deduplicated. A deletion elsewhere cannot reset the baseline.
- System floor:10GiB plus a separately supplied current remaining-peer allowance.
  The original16MiB pending-receipt reserve and8MiB individual JSON bound remain.
- Jobs:1 by proposal, at most2. Original GOMAXPROCS follows jobs and GOMEMLIMIT
  remains2GiB. The declared2GiB memory forecast is not measured aggregate RSS.
  Root must independently admit a separate aggregate owned-RSS ceiling. Current
  memory/swap are observed; a breached RSS/disk guard stops only owned work.
- Root dispatch and absolute invocation deadline:at most3600seconds total,
  including125seconds reserved for owned drain/postflight. Proposed work maximum
  is3000seconds. Prelaunch observations do not consume the command's nominal
  clock; actual command time is clipped to the remaining absolute deadline.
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
process_identity and the entire OwnedBuildProcesses class are copied byte-exact.
The process snapshot differs only by the explicit minimal observation environment.
The disk helper is parameterized for native roots and full charging of the new
root/input/evidence; its measurement/error semantics are retained.

The wrapper starts one new session, keeps observed PID+UID+start identities,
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
remain under the original absolute deadline. A forced external SIGKILL cannot
supply a clean-drain receipt and is never treated as success.

## Receipt and artifact boundary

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

Only syntax/source checks and the five explicitly synthetic guard-logic cases
are planned. Those cases use invented process-table DATA and mocked signal
functions to check retained nested ownership, PID-reuse refusal, full-scope
budget accounting, measurement-error retention and repeated cancellation during
drain. They do not launch a process family, compiler, SDK or Mac action and
cannot qualify actual Apple drainage.

All execution and staging remain the root owner's responsibility after
independent source review. Preserve the original failed sparse preparation
receipt; its correction materializes only original e8b5 index files.
