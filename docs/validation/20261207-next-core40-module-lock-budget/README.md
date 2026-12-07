# Original Core40 module-cache lock sampling correction

The single Core40 baseline attempt job_4952269eb184 stopped before XCTest. During the original SwiftPM resolver, the live allocated-byte sampler enumerated an owned Clang module-cache lock and then observed ENOENT after the compiler removed it. The controller correctly cancelled its retained resolver child; this was not a failed product test. Native dispatch was false and tests_run was zero.

The R2 source changes only allocated_owned_bytes in the exact original d250f092 controller. All 42 other top-level functions, including process closure, capacity, source/dependency validation, fixture selection and actual-case interpretation, remain byte-identical.

The known generated two-level cache/swift-modules/<uppercase-alphanumeric-key>/<module>.pcm.lock may disappear only while the controller retains exactly one eligible original-resolve or original-native40 Popen. Both existing phase flags are required. The same module-cache environment is used by resolver and native compilation; native recurrence is a source-based inference, not a claim that it was observed.

The exception requires an enumerated file leaf, ENOENT, the original exact owner record and ordinary canonical UID501 ancestors. It immediately rereads the leaf, re-enumerates once after a race, counts a replacement if present, and retains the larger observed allocated-byte sample. The 150000-node, 256-event, runtime and resource limits remain unchanged. Source/input files, other cache nodes, scheme/destination commands, unknown/retired/exited children and closed/finalizing phases remain strict. A live directory walk is never described as an atomic snapshot.

## Validation actually completed

The complete forward/reverse one-function source reconstruction passed. Both R1 and R2 drafts are retained. Independent PDF source review is SOURCE CLEAR and verifies the full inverse and all 42 unchanged functions.

27 GCP control-boundary probes passed against the exact R2 function with real isolated UID501 filesystem files and actual retained Python Popen objects. The original unfixed function reproduces the missing-lock exception. Positive cases cover resolver/native module locks, preserved native intermediates, actual replacement bytes and two sweeps. Negative cases retain strict source/control/path/phase/owner/error/finalization/identity and event-limit behavior. The process labels and controller flags are modeled; one permission fault is explicitly injected. All three owned probe processes exited0, were reaped and had absent PID/process groups, with no signals.

These are Python control-boundary checks. They provide no Swift, XCTest, App, device or native-runtime acceptance. The node ceiling and larger-of-two rule are also source-bound; the actual positive sweep pairs happened to have equal totals.

The prototype intentionally retains old R1 identities and is not executable under the old grant because its complete source hash changed. It must be incorporated into a new isolated Engine attempt with fresh exact control/spec/allocation bindings. Consumed workspaces, caches, grants, failures and evidence remain unchanged. No native retry, candidate acceptance, shared-branch change or deletion is authorized by this source publication.

Publication branch: codex/chatgpt-wave15-next-core40-module-lock-budget-20261207, based on qualified83eac610282470663ef9ae493070ee4576f07d49.
Root agent-47d24eb4e77347f6a89ad79ed46edd17; coordinated Engine owner agent-3f0aa566e5f5467cb3a39b8f30884658; independent PDF reviewer agent-ebb7b5e133444fe2b05edab1e3730b6d.
