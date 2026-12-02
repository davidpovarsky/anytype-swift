# Exact R7 compile-evidence consumer — source-only successor

Status: **SOURCE ONLY / NOT ADMITTED / PAIRED RUNTIME NOT RUN**.

This successor changes only the Windows preflight and Darwin live verification
of the retained R7 precompile outcome. The frozen `controller-source-r6` remains
the ordinary final-PASS implementation. This successor has no generic failed
build override and no fallback to R6.

## Exact retained outcome

The original c4d8 precompiler built the cumulative6843 Host test product and ran
its matching metadata command once. Both commands exited0 and drained. Its final
result remains `FAIL_RETAINED_NO_RETRY`: the original R1 resource reader returns
`os.getloadavg()` as a tuple, while the saved process JSON contains an array.
The original finalizer compared those representations and recorded precisely
two `RuntimeError / original-process-receipt-changed` errors. The final serialized
`build` and `binPath` dictionaries equal the complete original process files.

This consumer accepts only these immutable bytes:

| Role | Bytes | SHA-256 |
|---|---:|---|
| Original precompiler |82,977|c4d8aab626e040ffd4b35c21fc65677b9fb781bf0f842a5314280c1c44a49c23|
| Retained final FAIL |54,365|a834af402fd49af83b16ede8981b6c102ed12fa8a653b08322a8faf5b8350c09|
| Original build process |24,705|35d0656ba217e1a22d6e25107afa4add1b29a5c8abe4a74d89020c1bf88f7530|
| Original metadata process |6,874|ae2251acbe95858c7ad003560c1511c61d2edf28a6eb78bc7da9f788440dd61c|

The duplicated pure helpers have identical source and AST in both scripts.
They check full process equality and canonical JSON digests8f0c032d… /3121d19c…,
not a selection of process fields. Any changed final bytes, process bytes,
controller, error count, extra failure or final-observation failure is refused.
The original source, dependency, lock, toolchain, artifact, resource, command,
zero-runtime and false-activation checks remain required. The artifact retains
`rootCompileQualification:null`; no original receipt is rewritten.

## Separate root qualification and local copies

Root alone may produce the closed eight-key qualification:

- Contract:`pinkha-complete-darwin-compile-root-qualification-v2`.
- State:`QUALIFIED_EXACT_R7_COMPILE_ONLY_WRAPPER_FAILURE_RETAINED`.
- Fields:`contract`, `state`, `sourceCommit`, `artifactManifest`,
  `actualCompileResult`, `actualBinPathResult`, `actualFinalResult`,
  `receiptSerializationException`.

The exception has a closed exact value in both scripts. It binds the actual
root intakee336dda9…, independent review7dc00993… and root live-read25f4175b…
as original Google custody provenance. Those historical evidence paths are not
new machine-local file roles. The root qualification is separately hashed by
both admissions; it cannot be supplied by the original artifact itself.
The included template remains unadmitted, with the four actual artifact/result
pins null. This source packet creates no root qualification or runtime admission.

Windows adds only `darwin.compileResultCopy` and `darwin.binPathResultCopy`.
Each is an exact local copy of the original process file, with the same body
length/hash as the artifact and root qualification. Darwin reads the original
process files through its existing pins. Both require the same complete records
before the original native window can be used. No compiler, metadata command,
resolver, source installation or new test product is added here.

## Unchanged execution and finite DATA checks

`private_io.py`, the artifact schema, original c9/R1 helpers, native884 binary,
Swift6843 product files and dependency locks are unchanged. All forwarding,
private binary/RAM transport, one-shot cancellation, held generation, original
owned process drainage and runtime commands remain the frozen R6 bodies.

`check_r7_receipt_data.py` evaluates only the two pure predicates, their exact
constant and basic refusal/hash functions selected by AST. It never imports a
controller module or executes its imports/main/process functions. It joins the
actual receipt DATA, retaining the FAIL, and checks eight deliberately invalid
DATA mutations plus refusal of the unadmitted root template. It creates no
synthetic successful root qualification. These are source/DATA checks, not a
Swift/native test, relay run or runtime acceptance.

The original R7 result, logs, process receipts and failed job remain unchanged.
There is no compiler retry, wrapper PASS relabeling, UI activation, native artifact
promotion or paired acceptance. Root retains all later capacity/admission and
execution responsibility.

## Retained R6 design context

The following original design text is retained as historical context. Its
ordinary final-PASS prerequisite and dated pending-proof statements are
superseded only by the exact-R7 rules above; its execution/security boundaries
remain unchanged.

# R6 paired relay source references only

The three relay/controller Python files are byte-identical to frozen R5. Only the source witness points to the two-expression corrected precompile controller and its new index. Product6843/native884, Windows same-port private transport, one-shot cancellation, original owned drainage, Swift object/toolchain/source/artifact checks and all future actual admission requirements remain unchanged. No runtime or controller import occurred. R5 and its review/correction remain retained.

# Same-port Windows relay: R5 source candidate

STATE: SOURCE ONLY. None of these controllers has been imported or executed. Only assigned source/evidence reads and writes used the existing authorized Windows SSH transit to Google Ubuntu. No relay/forward, Mac action, Go/Swift compiler, test, service, private credential or live fleet configuration was used in preparing this packet.

This is new orchestration around the cumulative original native 884f17a5450f3d2a384a9572fafb6a0f2a36ad61 and Swift 6843cf2a012940d9048c97e52dbc99b5640eb812 bridge. It does not create an engine, identity, ACK, journal, capability or endpoint.

## Route and owners

The actual private native handshake determines P. Both forwards retain that exact unprivileged port and literal IPv4 loopback address:

| Existing owner | Concrete path | Authority/evidence boundary |
| --- | --- | --- |
| Root's Google runtime controller | New compiled cumulative884 selector and its original source/16-lock/6-service/17-private-input checks | Owns actual native PID identity, process exit, deadline and drain |
| Windows normal user DAVID | Foreground SSH development-server with local 127.0.0.1:P → Google 127.0.0.1:P | Retains actual client process handle, creation FILETIME, executable SHA and exact listener owner |
| Windows normal user DAVID | Foreground SSH scaleway-mac with remote Mac 127.0.0.1:P → Windows 127.0.0.1:P | Same existing authorized identity and strict pinned host keys; no direct Mac→Google authentication |
| Mac normal user m1 | Only the precompiled cumulative6843 selector | Original workspace lock, resource observation, process group and drain; real Swift journal semantics stay in the original test |

The retained original Windows publisher is a short-lived SSH/custody precedent. It does not qualify this new long-lived forward, binary-pipe custody, or Windows process controller. Existing aliases, normal owners and host-key authentication remain unchanged. There are no new keys, SSH config edits, public listeners, shared ControlMaster sessions, permission changes or service reloads.

Cumulative native884 now has a separate actual compile-only qualification: 6d607ff506e220e254514b39c1cf13ac54cfb8339bdad3be8eeda8823256df12. Root verified the new 104,662,032-byte ELF, SHA3b2e2f70dff36260144715c64d50dab1bdfd4f16df105a7a821d87903e2acddc, source/16-lock custody and owned drain. The draft records these compile-only pins; its Windows-local qualification path and every runtime admission remain unfilled. The old e308/6f88 binary and94f6 qualification remain historical and cannot satisfy the source check. This relay neither launches nor compiles a native binary.

## Separate precompile prerequisite

managed_identity owns the cumulative6843 R5 precompile packet. The relay consumes contract e4db5ad45cc9b41dc91222cb7ba84d029051b6ed652e38ba2c4f1fffafad4341, schema 734d677aaf366e93ba44a72fbe53c503ae5d66165de7e456eafa4dd7031ddb00, source manifest 8c782bf95bb94f073c97f971e7bf5b17e628f9e7e22ed5127a926c619413f6fc, and inventory formats 280b3c33cec4e694b435077c827d679f0d899065165b50fdba84e90e07873638. Controller 0d1502777d624b2ac66a2bc41fff7ac0bc3509f54aa3ac9009d45bcaf24bf2d8 requires the exact Foundation v4 split-proof closure. No actual Darwin artifact, successful v4 result or whole-root qualification is created by this source packet.

The historical proofs remain separate: Engine4, Integration4, corrected Integration1 and Host6 are fifteen reused outcomes. The only future new component is the corrected Host capture method; SSE normal/redirect/generation remain three separate scenarios. Current Foundation product/component574, historical fixturebf32 and prior product5704 are explicitly distinct. All failed overall results remain failed.

Darwin must be actually precompiled and root-qualified BEFORE the original native six-minute context starts. Root's runtime admission pins the completed artifact and separate root qualification. The shim never builds, resolves, restages source, restores the stale Integration lock, calls c9 main/materialize/source_packet, or guesses a bundle.

The unchanged runtimeArgv selects only NativeStructuralCompleteHTTPTests/testActualCompleteStatusAndOwnerDrainRetainFirstACK, with original Host package/.build-sdk, debug/jobs1, skip-update, force-resolved-versions, skip-build and the existing PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE define.

It hash-loads the unchanged c9 and R1 helpers. Exact effective cumulative6843 source has498 files with only the already-produced/root-reviewed b48 Integration lock override. Before/after source, locks, dependency body inventories, toolchain, actual bundle members and explicit three object witnesses must match compiled observations. Two bounded xcrun metadata calls verify selected Swift identity; they do not compile.

The separate root qualification contract remains pinkha-complete-darwin-compile-root-qualification-v1 / QUALIFIED_COMPILE_ONLY_NOT_RUN, with current6843 source, artifactManifest, actualCompileResult and mandatory actualFinalResult. The final overall precompile result must pass all final resource/drain/source/dependency checks. Build-process exit0 alone is insufficient. Windows checks local copies before SSH; Darwin rehashes exact originals and receipts. The artifact cannot self-qualify.

## Forwarding semantics and refusals

OpenSSH -L listens on Windows and connects on Google; -R listens on Mac and connects on Windows. The controller uses the existing two aliases, noninteractive authentication and StrictHostKeyChecking=yes. It disables agent/X11 forwarding, backgrounding and multiplexing. No key file or known-host/config contents are copied or read by this source preparation.

Mac GatewayPorts=yes can force a wildcard even when a client asks for loopback. The existing effective server policy must therefore be no or clientspecified before the remote forward. The scoped helper uses the actual authenticated SSH_CONNECTION context and existing m1 sudo -n authorization to obtain filtered sshd -T metadata. UseDNS=no is required so it does not invent a reverse-DNS Match Host identity. No unavailable/contradictory policy is repaired. PermitListen remains the existing server's decision. The actual post-bind listener must still be literal 127.0.0.1 and the normal user's sshd/sshd-session.

ClearAllForwardings=yes clears command-line forwards too; it is not used. Instead the effective alias must contain no inherited local/remote/dynamic forwards, ProxyCommand, ProxyJump, LocalCommand, RemoteCommand or SetEnv. Existing installed option support is a prerequisite, not assumed from current manuals.

ExitOnForwardFailure covers bind/setup failure, not destination reachability or native authenticity. No TCP probe or manufactured endpoint substitutes for the original nonce-bound authenticated HTTP calls. The relay does not make fixture HTTP requests.

A port conflict is terminal: no automatic rebind, port zero, extra listener, retry, or termination of an existing listener. Windows's resulting listener must belong to the actual retained SSH PID; Mac's must be the same user's exact-port loopback listener. Teardown closes only the owned client sessions and observes listener absence. It never kills Mac sshd.

## Private bytes

private_io.py admits only handshake and swiftResult roles under one explicit 0700 private root per host. Normal-owner regular files are bounded to 1 MiB, require private mode and one link, and use no-follow reads with stable inode/device/size/times plus exact hashes. The original hardlink publisher's short two-link interval is reported as not ready.

The unchanged native handshake's 15 closed keys travel through an owned binary stdout pipe into bounded Windows RAM, then through binary stdin to an exclusive Mac 0600 file. The genuine Swift result returns the same way. Neither body is encoded as PowerShell text, placed in argv/environment, printed, or saved on Windows. No token, nonce, runID or run-binding header enters public evidence.

Private writes use exclusive 0600 temporary files, fsync, exact readback, exclusive link publication, temporary-link removal, parent fsync and final readback. A failed partial is retained privately. Original DBs, journals and configs are never walked or packaged.

Only explicit metadata is public: source/input/artifact digests, byte counts, process identities/exits, bounded error codes, loopback listener facts and ordering. Raw SSH stderr is counted/hashed, never copied into a public error. Original Swift logs, handshake/result, protected journals and native DB remain private. Copying a real failure result is permitted; inventing a substitute result/ACK is not.

## Runtime order and drain

1. Root completes and reviews the separate Darwin precompile and split Foundation prerequisites, coordinates capacity/owner exclusivity, stages reviewed source/admission files and obtains allowed metadata. The relay's Windows preflight requires exact local copies of the actual artifact and separate root qualification before any SSH work.
2. Root alone starts the newly qualified cumulative884 native controller. The relay receives its exact gate-input SHA and a conservative native absolute deadline. All local copies and remote pins must refer to the same admission.
3. It waits boundedly for the original handshake, validates unchanged scope/URL/hash, establishes the two same-port forwards once, then copies the exact private file.
4. The Darwin shim acquires the existing component lock, verifies all compiled input/artifact custody, samples the original resource budget, and runs only the original selected method with skip-build.
5. Windows retains the remote command's open stdin as a lifetime lease. EOF/disconnect requests cancellation in the shim; the original c9 owner drains its own process group. This is cooperative cancellation, not an OS-crash/power-loss guarantee.
6. Actual Swift process/group completion precedes copying its genuine closed result back. The original native fixture owns ACK/hash/scope/read validation.
7. Teardown joins the remote owner before closing Mac then Google forwards. Windows terminates only exact retained process handles and rechecks exact-port absence within the outer cleanup deadline.
8. Relay success is deliberately RELAY_COMPLETED_AWAITING_NATIVE_OWNER_TERMINAL. Root must join original native exit/drain/public proof before any paired qualification. There is no runtimeQualified=true or activation=true state in this packet.

Native context remains 360 seconds. Runtime command maximum is 180 seconds and additionally constrained by the original c9 125-second drain reserve and absolute native deadline. All outer admissions are at most 3600 seconds; metadata calls have short finite deadlines. No timeout increases the context or retries a stage. Sufficient safe-drain time is required before launch.

Windows uses the process handle retained by the same CPython Popen object, GetProcessId/GetProcessTimes/QueryFullProcessImageName, and the actual executable hash. Foreground/no-proxy/no-background semantics keep the forwarding clients owned. A graceful CTRL_BREAK is followed, if necessary, by termination through that handle; never PID/name-based taskkill. Windows whole-job-object or crash-survival guarantees are not claimed. The Mac's original process-group and listener evidence is separate.

## Review and remaining admission

These are unexecuted sources, with AST parsing only. Source parsing is neither import nor runtime qualification. All GCP writes are confined to this new evidence directory; original code/worktrees/inputs remain unchanged.

Before execution root still needs: actual cumulative6843 build/final-result/artifact/root receipts; a successful corrected Host1/SSE3 result and final Foundation v4 root closure with Engine4+Integration4+corrected1+Host6 reused separately; fresh capacity/owner reservation; exact installed Windows interpreter/SSH/PowerShell pins; actual effective alias and Mac policy metadata; fresh private destinations; exact root native runtime input/owner contract; separate source review of this controller. The known native compile-only qualification is insufficient for any runtime step. Unsupported policy, missing proof, unknown inventory or a port collision remains a refusal.

No UIKit, app/device, embedded-product, cross-process identity, new global ACK, peer merge or production activation is claimed. A later real cumulative6843 run alone can provide the original protected-journal ACK-before-await proof; transport copies cannot.

## Primary source references

OpenSSH ssh.1, ssh_config.5 and sshd_config.5 at https://man.openbsd.org/ explain forward direction, setup-failure scope, clearing forwards and server GatewayPorts. Python's https://docs.python.org/3/library/subprocess.html defines binary pipes and Windows signals. Microsoft's GetProcessTimes and QueryFullProcessImageNameW documentation defines handle-based creation identity/image observation. These API references do not qualify the installed fleet or this new orchestration.

## Narrow source successor and remaining Foundation gate

All r1–r4 packets remain immutable. R5 binds6843 = cbc6 plus only the original574 UTF16 guard; native884 and its already qualified compile-only ELF stay exact. The native compile receipt continues to record the historical paired cbc6 source at compile time. source-witnesses.json separately records reuse for6843; no historical receipt is rewritten.

private_io.py is byte-identical R4. Windows changes only the fixed Swift source constant, with every function body unchanged. Darwin changes source/metadata pins and adds only the five Host proof-copy roles to verify_artifact. All other functions, safe cancellation, environment exclusions, exact backend paths and owned-process/drain behavior remain byte-exact.

The original c9 compilation failure, subsequent zero-method selector attempt, Integration fixture failure, corrected-one summary-parser failure and Host capture failure all remain retained. Root partial proofs qualify4 Engine,4 Integration,1 corrected Integration and6 Host methods independently. Foundation v4 requires only1 corrected Host plusSSE3, for15 reused+1 new=16 total components.

The exact required root is pro02-foundation-component-closure-v4 / QUALIFIED_FIFTEEN_REUSED_ONE_CORRECTED_HOST_AND_THREE_SSE. The required source-only controller is c56750bce93b9f35f604b9e924c5a29003c04e66, SHA126a82e3b47465746487c397a2242e70f064a0756f00d5655240f1a3f525b1ee. It installs the one guard from historicalbf32/50987 to current574/37db. The later precompiler installs only the three paired Host paths over that already-qualified574 effective496, preserving the guard,5704 actor hop, bf32 fixture and generated b48 lock. The runtime never installs source.

The immutable Foundation root keeps original custody paths. Three explicit local-copy pins—remainingControllerSourceReview, runtimeAdmission and actualEffectiveSourceInventory—match root bytes/SHA before parsing. Added failedHostResult/Process/Log, hostPartialRootQualification and hostSourceImpactReview retain the same exact custody. The runtime rehashes all file-pin roles in the closed28-field priorFoundation object. Nested runtimeAdmission refers to historical Foundation, not paired runtime authority.

## Cancellation and observed Swift Build mapping

Darwin handles its first lease/signal cancellation by recording a mark, disarming its alarm and ignoring subsequent cancellation signals. It never asynchronously raises inside the unchanged original wait_owned_process or its TERM20/KILL10 drain. A narrow resource callback checks the mark at the helper's existing resource-sampling boundary and otherwise delegates to unchanged R1 resources. Cancellation is checked again immediately after the helper returns and before any success state. Final receipt cleanup also suppresses later cancellation interruptions. There is no second process/drain implementation and no helper/global mutation.

All three entered owned roles (Swift path, Swift version and test) have final receipt/drain accounting. If a role's receipt is absent or its group is not confirmed gone, the result remains failed/unknown. Never starting the test is not proof that a preceding metadata group drained.

The actual metadata directory is exactly .build-sdk/out/Products/Debug. Production Store object is below out/Intermediates.noindex/PinkhaAnyHost.build/Debug/PinkhaAnyHost-t.build/Objects-normal/arm64; the two test objects use PinkhaAnyHostTests-p.build. These explicit paths are bound to the same scratch/backend and source roles. No filename/recursive fallback or false Products ancestry condition remains. Historical object existence does not qualify the new compile.

xcrun's selected swift entry is recorded then resolved, as original c9 does. Only the exact original pinned swift-frontend body/path/version is accepted; the original symlink is not refused merely for being a symlink. Runtime also excludes both native-artifact environment selectors, in addition to prior corpus/bridge variables, before installing only the original six private runtime inputs.

All changes are source preparation only. No runtime, installed tool, listener or cancellation path was exercised here.
