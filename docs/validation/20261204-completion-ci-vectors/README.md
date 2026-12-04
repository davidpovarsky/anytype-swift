# Original Pinkha CI cutover-vector admission

## Concrete baseline

Automatic Pinkha Tests #77, run47270507040/job144831698584, source21678e808, built the original full PinkhaKit package. The existing unchanged `testExportActualSharedCodecVectorsForIndependentNativeCoverage` failed because `PINKHA_CUTOVER_VECTORS` was absent.
The original source guard requires an explicitly owned output path and writes nine real shared-codec vectors. Baseline source/test and complete CI log are retained under `docs/acceptance/pinkha-completion-docx-preservation-20261204/ci-77/`; raw log SHA256 `f56605ef4d7b69ace977e142312cf3a2ab4d16579c0e75c4728b6c40addb24cf`. Do not duplicate the baseline run.

Official upstream develop was freshly read at `7f4faf14b1d14274564a182c223d408527ce028f`; the Pinkha workflow does not exist in its workflow directory. This is DOWNSTREAM_OWNED configuration; no upstream exception.

## Scoped implementation

Only `.github/workflows/pinkha-tests.yaml` changes. The existing unit-test step receives a per-run/per-attempt JSON output path in the runner's temporary directory. A final original GitHub upload-artifact action retains that exact file even when another test fails, unless the workflow is cancelled. Missing artifact is an error.
Existing test command, full-suite exit behavior, assertions, runner, Xcode selection, push/PR triggers, concurrency and notification actions remain unchanged. No source, package, dependency, native producer or release path changes.

## Ownership and validation

Task1221156145505880; root conversationconv-f3d749a0fdc446039333e82411318dfe. Isolated branch from shared8389cbeb. Exact workflow bca318a6 was tracked-clean in actual FINAL04 core/longdocs, PRO02 source, original dirty Anytype tree and FINAL02 Mac consumer at05:14 UTC. Current Asana/Heartbeat and sibling coordination showed no workflow owner; original App/SDK/Journal/T7 owners remain excluded.
YAML is parsed without YAML1.1 coercion of the `on` key. Structural comparison must preserve every existing value except the new environment on the original test step and the single artifact-retention step. The workflow path and artifact path must match exactly. This is static admission only.

## Runtime status

NOT_RUN at publication. The existing automatic workflow is the single runtime qualification; no manual dispatch or duplicate Mac suite is requested. This leaf requires an actual passing original vector-export test and a retrievable nine-vector artifact before completion.
The two existing PDF export errors and separate Swift Testing helper signal10 remain open. No whole-CI, App, sync, physical-device or TestFlight acceptance is implied.

Primary API references: https://docs.github.com/en/actions/reference/workflows-and-actions/contexts ; https://github.com/actions/upload-artifact/tree/v4 .

## Retained preparation failure

The initial source write failed before mutation because the new worktree inherited the repository's sparse checkout and omitted the workflow. The exact original blob and clean index were re-read. Only this worktree's target skip-worktree flag and file were materialized; no shared sparse configuration or peer checkout changed. Original traceback and readback are retained in `operational-error.json`.
