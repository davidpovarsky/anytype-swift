# Current original Ownership16 acceptance

This directory binds the existing UIKit-conditional ownership tests to current
App `c821f0c60a640cb2f6e8771919edcc700461caa9`. It introduces no product code,
replacement test, fixture, Swift package or native runner. Native execution is
**NOT_RUN** at source publication. Source or portable controls do not establish
Apple acceptance.

`SOURCE_MAP.json` records the complete 117-file `Modules/PinkhaAnyHanlin` tree,
the original workflow and validation inputs, the current App bridge consumer,
and all 16 exact methods. The first three methods cover editor replacement,
attachment replacement and account close during predecessor drain. The other
13 original test bodies remain intact. These tests exercise the original
external scene/client drain mechanisms; they are not just key-equality tests.

## Original producer and environment

The original workflow is `.github/workflows/pinkha-any-engine-port.yml`, step
`Test protected Hanlin recovery on iOS`. Preserve its actual build environment
and current complete SDK/native inputs. Do not replace them with a trimmed
Swift package. Do not fabricate CI run identity. First obtain the build owner's
finite resource admission and an actual owned simulator; no launch is implied
by this source handoff.

In `Modules/PinkhaAnyHanlin`, the original scheme preflight is
`xcodebuild -list -json`; the actual output must contain
`PinkhaAnyHanlin-Package`. The original command shape, narrowed to the whole
ownership class, is:

```sh
xcodebuild test \
  -scheme PinkhaAnyHanlin-Package \
  -destination 'platform=iOS Simulator,id=<ACTUAL_OWNED_UDID>' \
  -derivedDataPath '<PRIVATE_DERIVED_DATA>' \
  -resultBundlePath '<CREATE_ONLY_XCRESULT>' \
  -parallel-testing-enabled NO \
  -test-timeouts-enabled YES \
  -default-test-execution-time-allowance 180 \
  -maximum-test-execution-time-allowance 180 \
  -only-testing:PinkhaAnyHanlinTests/PinkhaHanlinExternalOwnershipTests
```

The existing original managed Apple producer must bind the complete source and
transitive dependencies, observed compiler and toolchain, actual environment,
compiled product identity, resources and process/device ownership. Its compiled
enumeration must select all 16 methods exactly. No skip selector is permitted.
The actual destination is an owned arm64 iOS Simulator, OS 27.0/build 24A434.
`swift test` on macOS excludes the UIKit methods and cannot qualify them.

## Original validation functions and current named scope

The historical `verify_native_test_execution.py --profile hanlin-ios` covers
three `KnownCreationRecoveryFilesystemTests` methods. It does **not** verify
Ownership16. This adapter leaves that original file and every historical
profile unchanged. After verifying its exact original SHA, it extracts the
unchanged `require`, `expected_methods`, `test_cases` and `validate` declarations
into a private namespace with a new explicit exact scope, `ownership16-current`.
The original flat enumeration reader comes unchanged from
`native_ui_transition_contract.py`, with its original `require` and `host`.

The result must contain 16 named Passed cases, zero failures or skips, exactly
the compiled original selection and the same owned UUID/runtime. Input JSON
hashes are mandatory and reread; original sources are checked before and after.
The result is create-only. The adapter does not emit or rewrite an xcresult,
fixture, historical receipt or producer result.

For read-only source binding before dispatch, copy this directory unchanged
from its actual tool commit, keeping the original App checkout frozen. Its Git
object store must contain that tool commit. Then run:

```sh
python3 -B verify_ownership.py \
  --source-root '<ACTUAL_APP_C821_ROOT>' \
  --tool-commit '<EXACT_OWNERSHIP_TOOL_COMMIT>' \
  --source-only \
  --output '<FRESH_ABSOLUTE_SOURCE_RESULT>'
```

After the original producer finishes, use its actual xcresult summary, tests
tree and compiled flat enumeration, with independently captured SHA256 pins:

```sh
python3 -B verify_ownership.py \
  --source-root '<ACTUAL_APP_C821_ROOT>' \
  --tool-commit '<EXACT_OWNERSHIP_TOOL_COMMIT>' \
  --summary '<ORIGINAL_SUMMARY_JSON>' --summary-sha256 '<ACTUAL_SHA256>' \
  --tests '<ORIGINAL_TEST_TREE_JSON>' --tests-sha256 '<ACTUAL_SHA256>' \
  --enumeration '<ORIGINAL_FLAT_ENUMERATION_JSON>' --enumeration-sha256 '<ACTUAL_SHA256>' \
  --udid '<ACTUAL_OWNED_UDID>' \
  --output '<FRESH_ABSOLUTE_CASE_RESULT>'
```

`PASS_ORIGINAL_OWNERSHIP16_CASES` qualifies only the source and named-case gate.
`completeNativeAcceptance` remains false: the actual successful original
producer, immutable transitive inputs and compiled product, simulator provenance,
resource compliance and observed physical process/device closure must also be
reviewed. This does not establish authenticated deployment, live Hanlin strip,
mounted editor behavior, whole-App acceptance, signing or release.

The portable controls use explicitly synthetic in-memory objects to exercise
rejection of partial, extra, skipped, duplicate, wrong-source and wrong-device
records. They are not saved or presented as native receipts:

```sh
PINKHA_OWNERSHIP_ORIGINAL_INPUTS='<EXACT_ORIGINAL_APP_ROOT>' \
  python3 -B test_verify_ownership.py
```
