# SynchronizedArray throwing iteration: original package route

## Frozen source and current authority

The product baseline is `93c11ac3bd0ca85e9abb212d2a4c94791fe39834`, with the original 2,066-byte SynchronizedArray and the new ten-method regression fixture. The candidate is its direct child `8685b943d07f9ec6ea67b72dec0cddd4bef79582`. It changes only the original forEach unlock placement to a defer immediately after the original lock acquisition. The 13,464-byte fixture is identical in both commits. The qualified source base is `cdd66b2399dc5e9ffb65f2e96e4cf5f4a6cf1011`; later documentation does not change either tested-source proposal.

Root e15fcfdc and Research 7dec895c have read the whole original/candidate product, every fixture method and every helper. Both verdicts are source-only. This proposal has made no Mac call, generated no Xcode project or package manifest, resolved no package, compiled no Swift and executed no test. The only present allocation is Engine source 64 MiB disk / 256 MiB RAM. Native allocation and the finite source/native controller/transport are separate future gates.

## The original target is present in both package and Xcode source

The unchanged `Modules/AnytypeCore/Package.swift` declares the dynamic AnytypeCore product, its entire `AnytypeCore` source directory, Swift 6 settings and the genuine `AnytypeCoreTests` target with dependency AnytypeCore. The default test directory is `Tests/AnytypeCoreTests`. All six existing fixture files and the new seventh fixture stay in that target. Selecting the new class for execution does not remove the other six files from compilation.

The unchanged App scheme `Anytype.xcodeproj/xcshareddata/xcschemes/Anytype.xcscheme` refers to `AnytypeTests/AnytypeTests.xctestplan`. That actual test plan independently lists `container:Modules/AnytypeCore`, identifier and name `AnytypeCoreTests`. The App project also links the original AnytypeCore product. The package tests therefore have an original declared target; this proposal does not create a replacement target or copy the class into a synthetic module.

The proposed execution working directory is the isolated checkout's `Modules/AnytypeCore`. Its original manifest is consumed directly. The expected package scheme is AnytypeCore and the execution selector is `AnytypeCoreTests/SynchronizedArrayThrowingIterationTests`. A future actual Xcode scheme-list read and actual hardware-destination read must establish that this scheme/destination is available. Missing membership or an unsupported destination is a recorded refusal; it is not permission to generate a substitute project, edit manifests or use a different test class.

## Complete original source and dependency graph

The complete original local closure contains 68 tracked files: 58 under AnytypeCore, eight under Logger and two under AppTarget. The new fixture makes 69. Baseline package bytes total 136,794; the candidate adds the ten-byte product delta. The 47 original AnytypeCore production Swift files all remain, including UIKit code. Every local Git path, literal mode, blob, byte count and independently calculated SHA-256 is frozen. The full original workspace support, code-generation documentation/templates and six old tests remain captured even when not compiled by this selected target.

AnytypeCore consumes the original local Logger and AppTarget packages. Logger retains Pulse, PulseUI, PulseProxy and Logging; AnytypeCore retains SwiftProtobuf. All three local manifests and their original platform and language settings are exact. The original App Package.resolved is a pin witness only. No synthesized or subset Package.resolved is installed into the package. The real Xcode resolver must create its own original-format lock, whose complete three identities and revisions must equal that witness before testing.

The remote pins are Pulse c102aaa266ac69a26d08ee6861da710283988e3b, swift-log 96a2f8a0fa41e9e09af4585e2724c4e825410b91 and swift-protobuf c6fe6442e6a64250495669325044052e113e990c. Their fixed public Git trees contain 1,028 tracked entries: 1,026 regular files and two literal symlinks in Pulse. The complete maps are retained. Future physical checkout validation must compare all entries, verify each Git type/executable bit and exact bytes/link targets, retain observed filesystem modes without chmod, and bind any SwiftPM-owned local origin/alternate to the exact private resolver cache and original upstream repository. It must not assume that a read-only checkout has writable 0644/0755 permissions or a direct HTTPS checkout origin.

The exact SwiftProtobuf manifest enables its protoc artifact by default. Its original artifact URL and checksum remain unchanged. PROTOBUF_NO_PROTOC is not set by this route. Every actual resolver artifact, including resources and links, must be captured; the earlier route's 87 files are historical evidence, not an invented count for a future resolution.

## Apple route and prior evidence

AnytypeCore and AppTarget declare iOS 17; original AnytypeCore sources import UIKit. The proposed native route is the existing arm64 hardware Mac Catalyst route on Mac1, using installed Xcode 27.0 / 27A266a and the original Apple SDK. Plain macOS SwiftPM execution is not a supported assumption for these sources.

The previously qualified SpaceRecency route compiled the same 68 original local-package blobs and the same 1,028 remote entries on destination `platform=macOS,variant=Mac Catalyst,arch=arm64,id=00006020-001C403E2233C01E`. Its actual baseline executed nine methods and its candidate executed nine methods. The frozen original-module map independently equals all 68 current original blobs. This establishes an existing whole-production-package route. It does not establish compilation or execution of this new test target; SpaceRecency used its own separate downstream consumer fixture.

The new phase uses a fresh exclusive private checkout, package cache and DerivedData profile. It will not reuse or mutate retained SpaceRecency, TaskStream, App/SDK or foreign caches. No simulator, connected device, original SDK producer or original App build is needed for this proposed package cohort. Any future claim beyond the package target requires a separate route and allocation.

## Finite future execution and result boundaries

The eventual reviewed controller must first verify current ownership, all canonical resource policies, every current lease and foreign/unknown reservation, the source identities, no existing phase path, and exclusive own locks. It must use the already reviewed masked spawn/registration and wait4 retirement lifecycle, cooperative bounded cancellation and permanent retained-handle retirement. Numeric observer results never create signal authority.

The intended bounded command sequence is the genuine Xcode resolver, exact pin/dependency/artifact verification, scheme and hardware destination verification, and one Xcode test action with one build job, parallel testing disabled and only the new original-package class selected. Proposed ceilings are 240 seconds for resolution, 90 seconds each for scheme and destination reads, 900 seconds for test/build and 60 seconds per method, within a 2,100-second controller ceiling including 180 seconds reserved for cleanup. Those values are a source proposal, not an issued launch.

The baseline outcome is unknown. Record exact pass/fail/skipped counts and raw assertion failures for the ten named methods. A compile-only, resolve-only, admission or observer failure remains that actual failure and never becomes ten executed methods. The candidate remains unallocated until the actual baseline's complete results, closure and custody are independently accepted. Both runs must use the same complete fixture and original dependency graph.

The fixture's synchronous original-lock probe records and asserts any failed release before same-thread cleanup of its exclusively owned array. Baseline cleanup cannot turn a failed assertion into a pass. No current throwing App caller or current App crash was observed. Queue timeout is a test failure with retained objects; it is not worker closure or closure deallocation. The native supervisor must still close every actual process independently.

## Capacity and immutable custody

The conservative native proposal is 2.5 GiB incremental disk / 2 GiB RAM, plus the existing 64 MiB / 256 MiB source/wrapper allowance, following the earlier cold whole-package route. Earlier measured DerivedData, failed-phase and archive sizes are cited as historical bounds, not a new physical footprint measurement or a reason to reuse its cache. This target additionally compiles all original test files. No reservation is active from this proposal.

The canonical 4 GiB OS disk floor and current memory headroom rules remain unchanged. Root, Research, PDF, every foreign owner and the retained old TaskStream pending record must be accounted from fresh exact records at future admission. Current PDF baseline custody is still held; this source proposal grants no overlap with it or with queued TaskStream O7.

Custody must retain the complete original source snapshot, all 1,028 dependency entries and their private Git/cache provenance, the actual resolver lock/artifacts, the complete owned workspace including partial .build and .next state, Build/Products, xcresult, keepAlways attachments, raw logs, all controls/inputs, leases, child identities and independent closure. Capture absence truthfully when a phase refuses before those roots exist. Readback must stream and hash the entire archive with exact membership/type/mode/link checks; access-time changes caused by a read are not source corruption. No archive, cache or unknown-owner cleanup is authorized by this plan.
