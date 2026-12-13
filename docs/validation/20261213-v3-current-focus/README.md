# Current focus lifecycle acceptance: c821, 23 methods / 39 cases

Status: **source and portable control validation complete; native execution NOT_RUN**.
This is an explicit current profile for the already committed App test source. It
does not change an App test, a fixture, the historical 22/34 profile, the c048 UI
controller, or an existing result. It does not represent the four Stage1 UI runs,
App174, full UI parity, a physical-device run, or Release acceptance.

## Source and evidence boundaries

| Input | Immutable source or hash |
| --- | --- |
| Current App | `c821f0c60a640cb2f6e8771919edcc700461caa9` |
| Current test | `AnytypeTests/Pinkha/TextBlockFocusLifecycleTests.swift`, 48,798 bytes, SHA256 `ba693b31c9b059513c352eaae1b2276d8fb9247f24ffef6495165e6476decaa4` |
| Historical test | `2fbc3e1a4a0e4dfa2f20e49f5c649900632bf764:AnyTypeTests/Pinkha/TextBlockFocusLifecycleTests.swift`, 44,681 bytes, SHA256 `2b1d3dbe3ad8c1e6e262eeea15a99e0c292dd693118f926c893f7bf9dfc8ac0b` |
| Historical profile | `Tools/CurrentAppleValidation/combined_heart_semantics/build16/focus_lifecycle_profile.py`, SHA256 `c495985b9afc278c13ec8900049f9835cee5fd74fc368e2e7b264ecf718c5812` |
| Current App admission API | `c0480dad97545594ac4c92a7f2afd57c6e562b66:Tools/PinkhaV3UIAcceptance/current_ui.py`, SHA256 `b7c415ecc61179f45837444db31e3e8eba6e309e134deb3b3488738a39a40c88` |
| Original current host consumer | `Tools/CurrentAppleValidation/combined_heart_semantics/build14/combined_host_acceptance_current.py`, SHA256 `d6c3e0f9109f548216ab7e8a9986f77cb7839b6279bc27c8648da8cb0259bd3b` |
| Current source map | `Tools/PinkhaV3FocusAcceptance/SOURCE_MAP.json`, SHA256 `e8b8df8dd1c2d6849f102227be93b482520e25eb59ad584e0e8406b786ae18f3` |

The historical declaration inventory contains 22 methods and 34 argument cases.
All 22 declarations and their original argument collections remain identical in
c821. Twenty original method bodies are byte-identical. Two original bodies have
additional `keyboardInputLifetime` assertions:

- `reusedCellDoesNotPreserveDifferentPendingOwner`
- `sameInputOwnerSurvivesForkAndExplicitReplacementEndsComposition`

The new method is `keyboardBindingDoesNotSurviveRetiredInput(change:)`, with the
five literal cases `detach`, `nonediting`, `locked`, `editorContext`, and `refocus`.
The whole source difference consists of insertions. The stored inverse operation
restores the exact historical source hash. See `SOURCE_PRESERVATION.json` for
per-body hashes and `historical22-current23.diff` for the full source difference.
There is no claim that all 22 old bodies are byte-identical.

## How the explicit profile uses the original gates

`current_focus.py` verifies the original API bytes before loading them. It retains
the original declaration parser, enumeration traversal, host result checks,
literal-argument comparison, iPad/device validation, and zero-failure rules.
The complete historical `validate_enumeration` and `validate_results` functions
run in a separately named module with the exact current source map.

The original consumer's `invocation_selectors` and `host_validation_module`
functions are also unchanged. Their private import namespace selects this
explicit current profile. No historical file or process-global `sys.modules`
binding is replaced. The original consumer still selects the complete validated
focus suite, checks exact compiled enumeration before testing, creates its own
device, uses its original scoped descriptor and inverse checks, and validates
the actual xcresult and all 39 argument cases. A Swift Testing parameter filter
that silently ran no cases would fail these original checks.

`run_focus.py` admits a genuine current App build through the pinned c048 API.
It requires the actual terminal BFT success, immutable producer and environment,
source/dependency inventory binding, physical process return, original A2UI input
proof, actual toolchain, original SDK check, private Products copy and integrity,
and actual App codesign verification. It accepts only clean physical c821 source
and a separately committed tool delta restricted to this tool/docs scope.

The resource-limit file is explicit and SHA-bound. The selected iPad device type
must be present in a fresh simulator inventory under available iOS 27.0 build
24A434. The original consumer creates a new owned device; no existing UUID is
invented or substituted. The original allowances remain 300 seconds per method
and 600 seconds for the host suite, with independent live resource supervision.
This focus scope uses `editor=False` and does not inject a document fixture or
engine preference.

The private execution root is checked against App source and retained DerivedData
before it is created. Cleanup preserves owned witnesses, shuts down only its own
created devices, closes/observes its recorded process groups, and rechecks private
Products. A read, preservation, shutdown, process, or integrity error prevents a
PASS. Cleanup errors are recorded without abandoning attempts for other owned
groups. Signal handlers are restored even if final result writing fails. No
simulator erase/delete operation is part of this runner.

## Portable evidence

`CONTROLS.json` is the exact GCP result of the nine portable controls. The command
exited zero, with 9 tests in 0.215 seconds (0.344156966 seconds for the process).
The controls cover source and original-validator byte mismatch; omission, extra,
duplicate, and disabled compiled identifiers; missing current methods; omitted,
duplicate, skipped, or unrecognized argument nodes; original iPad/device rules;
and the explicit private profile binding without global import mutation.

The controls used synthetic result dictionaries solely to test rejection logic.
They are not simulator receipts, App acceptance, or runtime evidence. The profile,
source map, and all tested validators are unchanged after that run. The native
runner subsequently received the two documented path/cleanup changes and passed
Python syntax inspection; it has not been executed on a Mac.

Exact command used for the portable controls, from the tool directory:

```sh
PINKHA_FOCUS_SOURCE_REPOSITORY=/mnt/development/projects/pinkha-shira-v3-49d39a71.git \
PYTHONDONTWRITEBYTECODE=1 \
/usr/bin/python3 -B -m unittest -v test_current_focus
```

## Dispatch after an actual App PASS

First use the original current App row creator and the published dispatch binder
to produce an actual App174 admission from the completed current BFT, dependency
capture, runtime inventory, and resource limits. Its `COMPOSED_NOT_ADMITTED`
status is not a test PASS. This focus runner re-runs the required physical App and
dependency admission itself and never consumes App174's test status as its own.
The BFT attempt is explicit input to the existing creator/binder; no receipt is
rewritten when the successful attempt changes.

Transfer this committed tool directory byte-exact, retain c048 `current_ui.py`,
and make the exact tool commit available in the App repository object database.
The tool commit must descend from c821 and modify only this tool/docs scope.
Supply the observed iPad type and actual owner-approved capacity file. The
following environment variables represent required actual inputs, not generated
IDs or substitute evidence:

```sh
"$PINKHA_FOCUS_PYTHON" -B "$PINKHA_FOCUS_TOOLS/run_focus.py" \
  --base-admission "$PINKHA_FOCUS_APP174_ADMISSION" \
  --base-admission-sha256 "$PINKHA_FOCUS_APP174_ADMISSION_SHA256" \
  --api "$PINKHA_FOCUS_C048_API" \
  --tool-commit "$PINKHA_FOCUS_TOOL_COMMIT" \
  --device-type "$PINKHA_FOCUS_OBSERVED_IPAD_TYPE" \
  --appearance light \
  --resource-limits "$PINKHA_FOCUS_LIMITS" \
  --resource-limits-sha256 "$PINKHA_FOCUS_LIMITS_SHA256" \
  --root "$PINKHA_FOCUS_FRESH_PRIVATE_ROOT"
```

The Python interpreter must satisfy the existing c048 requirement for Python
3.11 or later and the required digest capability. The App producer toolchain is
Xcode 27.2; the consumer checks the actual tools and the original iOS 27.0 runtime.
It does not infer the developer directory from the default `Xcode.app` alias.

Only `evidence/RESULT.json` with `PASS_CURRENT_FOCUS23_39`, exact 23 methods / 39
argument cases, actual xcresult/runtime proof, and successful owned cleanup is a
native PASS for this profile. At publication, this native result does not exist.

The first four Stage1 configurations retain priority when the App becomes usable.
This focus scope and the original UI frontier census remain separately reported.
