# DISPOSABLE product-source audit at the current original App cohort

## Actual source observation

Mac2 read-only scan of original checkout
`/Users/m1/builds/pinkha-final02-20261203/source`, completed
2026-12-03T23:03:19Z. Exact commit
`c2ab7fbb5b3e932f7a50cad0baf203903d54f428`,
tree `c2f2282d11b1268693bbf341f1fd18779282c3b4`.

The scanner read **all 3,747 selected original Git blobs / 24,694,626 bytes**
for application and module production source and app localization. Each blob's
content hash matched the immutable Git identity; strict text decoding succeeded
for every file. No missing inputs, binary exclusions, decode errors or lazy
fetches. Actual HEAD and selected working tree were unchanged and clean before
and after. The ordered source manifest digest is
`0c7cc377909e09a44e84abd7b09dc7853d4b6860b0f0fb3ef251a7e4e4ff8012`.

## Findings

Case-insensitive search found **39 occurrences in 22 files**:

- 15 diagnostic/acceptance-fixture observations and explicit owned-test flags.
- 23 references in separate command-line probe executable targets.
- 1 existing Home prewarmer comment about short-lived storage instances.

No occurrence is ordinary product UI copy or the old user-facing trial wall.
The nonobvious source-capture and semantic-editor occurrences were reviewed in
their complete original files: they gate diagnostic observation only. Real
product capture/edit authority is independent. The four original package
manifests explicitly separate the probe executables from product libraries.
These source findings are recorded with exact Git blobs in `source-scan.json`.

No production/acceptance guard, test, fixture, SDK, cache or user data was changed.
The old literal user-facing gate was already removed; it was not implemented
again. Historical native and device acceptance retain their original scope.

## Limits and failed preparation retained

This is source/literal evidence, **not native or UI acceptance**. Runtime
permissions, real document editing, original GATE-02/03 and physical-device
confirmation remain independent.

The first attempt stopped because `rg` was not on the host tool PATH. A bounded
working-tree fallback timed out without a receipt. Neither establishes absence
or a product failure, and both raw outcomes are retained. The final qualified
scan uses one immutable local Git-object batch, strict decoding and explicit
checkout fences; it completed in the original tool's 2.81-second execution.
The preceding bounded Git grep helped diagnose input size but is not substituted
for the complete final decoded scan.

The included scanner is the exact script executed. It performs only read-only
Git/process calls and in-memory analysis; it does not write into the application
checkout. All source and local preparation dependencies remain untouched.
