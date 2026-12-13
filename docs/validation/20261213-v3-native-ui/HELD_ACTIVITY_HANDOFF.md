# Positive local Hanlin activity — separate NativeApp scopes

Source candidate only. Swift compilation, the separate NativeApp UI build,
visible native geometry and runtime acceptance are **NOT_RUN**.

## Exact source

Parent adapter: `0eaf1bba03a27198fda993599a152e2d98e58e67`.
Frozen application: `c821f0c60a640cb2f6e8771919edcc700461caa9`.
Frozen SDK: `58a3ade7353cc083263124730e246560eeb14daa`.
General guard BASE: `c0480dad97545594ac4c92a7f2afd57c6e562b66`;
`current_ui.py` remains byte-exact b7c415ec.

NativeLaunch: 371,006 bytes, SHA256
`7c47ad6f3d85b6678451d08a91b330fa7ddea4e63a778107390bb32b5d03385e`.
The only Swift change after 0eaf is the 28,209-byte marked activity block
`aa502d4e3a5ff4b26cf90a3a6d7a00f82a684ca37e64bbd80421b7e25c35d9ce`.
Removing it reconstructs the entire 342,795-byte 0eaf file, including all 29
prior methods, catalog helpers and fixture declarations. The existing further
inverse reconstructs the complete original 28-method source. History is unchanged.

No App, SDK, Stage1, general guard, existing fixture/protocol, historical result,
original project generator, descriptor binder, enumerator or xcresult parser is
changed. The NativeApp runner must be rebuilt from this exact adapter source;
a prior runner cannot supply the two added compiled selectors.

## Two distinct actual runtime requirements

| Stage | Added method in PinkhaAnyNativeUITests / NativeLaunchTests | Required result |
| --- | --- | --- |
| `hanlin-local-activity-completion` | `testHanlinActualHeldStreamStripThenCompletion` | First original SSE event really delivered, stream held within 30 seconds, actual line visible above original navigation with actual 3-pixel geometry, then all six original protocol rounds and every original native assertion, idle line absent after drain |
| `hanlin-local-activity-cancel` | `testHanlinActualHeldStreamStripThenOriginalStop` | Same real held stream and geometry, actual original Stop click, real peer transport closure and completed handler, zero delivered responses, idle line absent, exact document and cold-reopen identities retained |

Each runs independently with a fresh owned simulator and the original compiled
Heart onboarding preparation. A separate `hanlin-original-settings` invocation
checks the original Any root Settings route. It does not claim retained mounted
editor behavior or active-run accessibility through a modal sheet.

The cancel result explicitly retains the original provider's
`response_delivery_failed`, phase 1, responsesDelivered 0 and complete false.
Its new verifier accepts only that distinct transport-cancellation scope. It
cannot turn the original six-round verifier into PASS. Completion must pass the
unchanged original verifier. Each Native invocation still needs actual compiled
enumeration, exact selector in xcresult, 1 passed / 0 failed / 0 skipped, exact
arm64 iOS 27.0 / build 24A434 destination and closed owned process/simulator scope.
A single activity result never sets whole-P0 `activeOnlyStripAccepted` true.

## Provider boundary

The new `activity_fixture.py` is a separate test-owned timing entrypoint. It pins
and reuses the original fixture d0ca3d25 and protocol 7f43edc5 from App c821;
original function code objects and handler/protocol execution remain unchanged.
Only the module-context entrypoint and server subclass differ. Actual child
receipts and stop checks bind the wrapper path/SHA instead of mislabeling it as
the original file. Original TLS, authentication, private configuration, finite
lifetime, original six-round bodies and secret handling remain in force.

Arm/status/release use the original authenticated control channel. Arm is allowed
once, after the original scenario is registered and before the first request.
The first SSE event is flushed before the fixed 30-second hold begins. Completion
may release once; cancel cannot. Cancel requires actual TLS EOF/close or TCP reset
and rejects owned server cleanup, unrelated read errors, deadline expiry and
unexpected input. Original source context is provider-only and removed even on
command failure before XCTest. No App test flag or additional runner key exists.

## Actual source and portable validation

`HELD_ACTIVITY_CONTROLS.json` records actual Python 3 execution, complete command
lines, source inventories before/after and raw stdout/stderr hashes:

- 33 admission controls passed, exit 0, no failures/skips. The 24 original
  admission controls retain their method bodies; one prior catalog count/shape
  expectation was explicitly updated for the new source, and five controls were added.
- 14 timing controls passed, exit 0, no failures/skips. These used real owned
  loopback TLS, original CLI spawn/identity/stop, exact complete six-round payloads,
  actual peer shutdown/reset, cancellation rejection by the original completion
  verifier, negative auth/trust/expiry and provider-only environment scope.
- Ayala independently reviewed the exact Swift block, source UI/Stop seams and
  completion preservation: SOURCE_CLEAR. This is not compiler or runtime approval.

The geometry, native fields under the keyboard, model picker, AX exposure,
network cancellation propagation and completion within the fixed hold deadline
remain actual Apple runtime gates. Failures must be preserved and investigated;
no fixture, selector, deadline, native expectation or original assertion is
relaxed to convert failure into acceptance.

## Execution entrypoints

Use the unchanged current workflow in `Tools/PinkhaV3NativeUIAcceptance`:

1. `produce_ui.py`: new exact adapter source, original UI-only project projection,
   one NativeApp runner build. No App/SDK build.
2. `prepare_admission.py`: successful actual current App BFT and this actual runner
   build, exact source and dependency proofs, an explicit stage from the table.
3. `run_ui.py`: one fresh actual Native scope. No redundant `--admission-only`
   preflight is needed; the actual run already performs full original admission.

The original 600-second per-method allowance and compiler/command gates remain.
Root supplies actual capacity and the five required positive resource limits;
the original 2 GiB free-disk floor and maximum four jobs remain. Provider RSS is
included through its observed PID/birth witness. This source delivery launched
no Mac process, simulator or native test, and requires a coordinated Apple window.
