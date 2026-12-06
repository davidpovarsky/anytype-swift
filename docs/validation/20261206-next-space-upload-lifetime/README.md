# Original Space upload Task lifetime and cancellation

Task 1221199517727697. Worker agent-3f0aa566e5f5467cb3a39b8f30884658, conversation conv-255b921ab603498188a57fe1ea49dfdb. Source base: qualified 9fb318083eb38cafb2cb1801963109c995ac6811, including the normally integrated upload security-scope f134 delivery.

## Product boundary

The original service used separately synchronized dictionary operations, created a Task before registering it, and published nil-error success from cancelAllUploads while the Task could still return a second terminal result. The current original logout consumer calls that API. This continuation changes only private registration/cancellation/terminal ownership and ordered publication in the original SpaceFileUploadService.

The actual Task is registered while the same private lock guards its admission. Cancellation removes each active registration and queues CancellationError; actual Task.cancel occurs outside the lock. A late completion can publish only while it still owns that registration. A single private publisher preserves the lock's event order while calling the original AsyncToManyStream outside the registry lock. No await, external handler invocation or last Task-handle release occurs under that lock.

This is cooperative local cancellation and publication ownership. Already-issued file/RPC operations may complete. No middleware rollback, atomic logout drain, durable ACK, actual external picker grant or whole App qualification is claimed.

## Preserved original components

The original protocol and public methods, security-scoped copy helper, ServicesDI factory, FileActionsServiceProtocol/implementation, ImagePicker types, Auth/LoginStateService and full AsyncTools package remain unchanged. Previous nine upload test bytes remain SHA256 1d8948bf1ced3aeb67f2ff5a0092c0e3c59a17fb52203f74ea25424fc0d34184.

## New genuine fixture boundary

Nine new methods run the actual service and Tasks with the original protocol/model types, owned real FileManager copies and the original AsyncToManyStream. A deliberately cancellation-uncooperative protocol fixture opens its real checked-continuation gate and then returns or throws; its response is explicitly not an RPC ACK. The fixture records Task.isCancelled and exact original/copied bytes.

The original stream buffersNewest(1), so stream observations never prove a publication count. Late-state tests instead release all owned service/dependency references after opening every gate and wait for actual dependency deinit. The original service owns that dependency, and every original task owns the service until its closure returns; this provides a genuine lifetime fence. Only then does a fresh iterator read the stable last original state. Timed-out lifetime or observer drains fail and retain all owned files. The 128 fast empty-batch method is a stress/lifetime control, not proof that a particular register-after-finish interleaving occurred.

Original baseline and candidate will compile the same fixture bytes. Baseline executes these nine new methods; candidate executes these nine plus the prior nine unchanged. At this source freeze, native compilation/execution are NOT_RUN.

## Ownership and routing

Fresh exact-path audit covered Mac1 86 worktrees/18 commons, Mac2 52/37, GCP31 current worktrees, current Asana engine/editor/task owners and Heartbeat, and GitHub9fb exact preimages. No overlapping dirty path was found. Historical 65 GCP plus one Mac1 missing registrations remain UNKNOWN; they do not release ownership. Source-only forecast64 MiB/128 MiB; no native/cache/device allocation yet. A future genuine f34 SDK-model/full-original-AsyncTools gate requires exact source/pins, current RAM/disk/device ownership and canonical mac-process-admission-policy-20261202. Process counts remain diagnostics.

## R1 admission refusal and exact cache reuse

R1 source a53ad45420c4cab4876df30e037246eb2e6842fd stopped before any resolver/compiler/simulator: the controller chose a new owner-record filename although the canonical plan under explicit Xcode27.2 resolved the already owned upload9 cache. Raw zero-test packet: /Users/m1/builds/pinkha-next-upload-255b921a/evidence/original-space-upload-lifetime-baseline9-r1-no-dispatch.tar.gz, SHA256 fe5a53eada34f9bd0109cf62cb2997ab9844a4937f4493f2da02a2d08f5ef374. No guard was removed.

The preceding read-only plan had omitted DEVELOPER_DIR and therefore observed different toolchain keys; no new cache was created by that read-only plan. Actual canonical mac_storage.py SHA612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9 hashes xcodebuild -version. The original existing owner record exactly matches this same conversation/agent/workspace and cdb7978a3a46d6dd87d9f957 /0d3530f4b5b78796325dfa38. All107 current Products files match the immutable executed R8 packet; all16 original source and863 dependency inputs remain exact. Read-only proof upload-lifetime-owned-cache-reuse-proof.json SHA256 e1e16d73d6709af8114c48905ddfb15a2f0baee4e654782646a73b8ee451703d is included in the R1 packet.

R2 uses that original owner record with unchanged exact identity checks and locks. It preserves the separate lifetime-source worktree and old tested4ffa checkout, while reusing only our sealed compatible native cache. Root's announced archive512MiB forecast was explicitly released after actual process closure; producer10GiB future disk, OS4GiB disk and actual measured memory/OS/ownership requirements remain. Product and all18 fixture methods are unchanged by this controller correction. No native success is claimed before actual execution.

## R2 genuine resolver drift, rejected before native

R2 source c78b89216c977f207658dbb0a23023c61651f125 resolved the changed local project and selected Swift Collections1.7.7 (1fafba0208bc3daf47ecd707fc41d2f40c4337e7), while the unchanged original host lock requires1.3.0 (7b847a3b7008b2dc2f47ca3110d8c782fb2e5c7e). The existing strict revision guard rejected this before compiler or tests. Resolver0 is not product acceptance. Original sources and SDK inputs remained exact; actual generated lock, resolver log and observed checkout manifests are retained in /Users/m1/builds/pinkha-next-upload-255b921a/evidence/original-space-upload-lifetime-baseline9-r2-pin-drift.tar.gz, SHA256 66a58e1802ec3f755bfb4a2d7ff44e57ecd27bb8c06de268a169935c1b1a2699.

The successor seeds only the exact prior executed original two-package consumer lock (SHA73c8205c9041a8ee110aa74177a90b577a5eb73347c3011f2ec2d43c92fef29d), checks both complete pin records against the unchanged original host lock, and invokes installed Xcode resolver with -onlyUsePackageVersionsFromResolvedFile and -skipPackageUpdates. Actual Xcode27.2 -help confirms these enforce recorded versions and suppress remote updates. No package manifest, source dependency declaration, original pin or SDK is changed. Generated originHash may reflect this separate local source path; every actual consumed revision and all before/after bytes remain strict gates. Source manifest now also binds the exact consumed lock. Product and all old/new test assertions are unchanged.

## Actual original baseline result

Source d4fbe8726dcf0b13dcf858e9e0e3ce622bed5dce executed on the owned original iPhone17 /iOS27.2 simulator, using the genuine original SDK models and full original AsyncTools. Native exit65 at2026-12-06 11:32:56 UTC; nine methods:2PASS,7FAIL,11 assertion failures,0unexpected/0skip. The failures expose cancellation reported as success and late canceled old-Space results overwriting the new Space. The normal completion and128 fast-empty lifetime controls PASS; no particular registration-race interleaving was observed or claimed.

All18 source/config inputs,863 original dependency inputs and116 SDK inputs were unchanged before/after; actual pins stayed4c3ea81f /7b847a3b and generated lockSHA73c8205c. Full source/log/xcresult/Products/dependencies and independent controller6454/resolver6511/native6584 PID/group closures are sealed in /Users/m1/builds/pinkha-next-upload-255b921a/evidence/original-space-upload-lifetime-baseline9-r3-native-failure.tar.gz, 125666929bytes, SHA256 0bd3ec0f1accc83cb4c4f865d89b0a40106c8631a6a8e974542fcbf15e76f78d, 2076indexed members. Exact borrowed device returned Shutdown; no reset or foreign process mutation.

The candidate will execute all18 methods (the same new9 plus prior9 byte-identical). Candidate native remains NOT_RUN at this receipt. Neither source review nor baseline compilation is a candidate pass.
