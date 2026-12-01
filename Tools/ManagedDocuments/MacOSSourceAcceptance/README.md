# Original native source-v1 macOS acceptance

Status: source-only acceptance driver. A committed driver is not a test result.
The sole Apple runner must record the real compiler and executable outcome.

This executable adds one focused native acceptance selection:
**unified-documents-macos-source** (target **MacOSSourceAcceptance**).
It borrows the original public runtime/session/service and Unified Documents SDK.
It creates a synthetic native account and Space using the original authentication
and Space bootstrap, with one native engine in the process.

## New coverage

The driver verifies five source-v1 behaviors:

1. All four source-v1 capability versions on the original global route consumed
   by Host and on the bound unified route; original signed source creation and
   exact original-operation retry, followed
   by generic Unified Documents identity/read admission with byte-exact Hebrew,
   decomposed Unicode source identifiers and a workspace distinct from Space ID.
2. Local adoption has a durable local readback receipt and no newly signed
   change. Identity inspection is never an operation ACK.
3. A source update keeps its native root/logical/projection. A later edit through
   the original generic editor changes the text. Source recovery retains the
   historical signed operation and source CAS without replaying old text.
4. A 65,537-byte binary asset uses the source-specific native authority path.
   Exact retry with the original upload CAS keeps one file ID and exact bytes.
5. The original session drains, its journal closes and the runtime stops.
   Sequential restart on the same synthetic native directory and account
   reacquires the original native source journal. Restored serialized source
   inputs recover their historical signed or local-adoption receipts while the
   latest edited content and asset remain readable.

This is native stop/start in one OS process. It is not process-kill recovery,
iCloud recovery, an Apple Notes importer, Annotation Exchange acceptance,
three-application UI acceptance or peer replication. The synthetic test-driver
checkpoints are atomic/flushed evidence files; they do not implement a second
production journal or document database. The native original database remains
the authority for operation recovery. Recovery material stays in memory.

The earlier **unified-documents-macos-native** six-check probe is unchanged and
must not be selected again for this new gate. Managed enrollment, ordinary
creation-v2 CRUD and the accepted native P2P/oversized-union suites are not
repeated here.

## Exact prerequisites

Use the owner-controlled isolated Mac source checkout containing the public Host
source-v1 APIs first pinned at
53cc23185040a442d9c89a01354d1c50ea6a59cb, plus the final approved exact dependency
locks and runtime selection. Do not mutate the accepted original probe checkout
or its existing build products/locks.

The sole Apple runner must install the freshly frozen source-v1 original macOS
Lib.xcframework, verify its source/build receipt and actual library SHA-256, and
build this target with that exact artifact. The native source must match the current versioned qualified-native freeze
manifest. The earlier bf7729 snapshot is retained as superseded evidence because
its capability advertisement omitted the global route consumed by Host. The
corrected approved successor must be recorded explicitly; old d527 artifacts
cannot pass the source capability gate.

Use PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-source-v1. This selects
Dependencies/ManagedSourceMiddleware/Lib.xcframework and the separate public
AnyEmbeddedBuild.pinkhaUnifiedManagedSourceV1 profile. The probe refuses the old
d527 profile and requires nativeSourceCommit
061dde6aa875bd275e1f45ce0763bee6de0d59b1. The qualified source manifest is
bb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a.
The selector and recorded commit alone do not prove which binary was linked.
The Host client requires both managedSourceBinding=1 and
managedSourceIdentityAdmission=1 from the actual native runtime. The asset gate
also exercises the independently qualified source asset path. No fixture,
feature override or replacement HTTP server is allowed.

The manifest deployment floor is macOS 14 and Swift tools 6.0, matching the
previous Foundation-only public consumer. Record the actual compiler, SDK and
observed Mac OS; execution on the build Mac does not qualify all OS releases.
Any necessary platform adjustment must be an explicit source change.

## Invocation and evidence

The executable takes exactly two arguments:

1. A fresh JSON evidence path under /Users/m1/validation, with an existing parent.
2. A bounded runner-input JSON file with these required fields:

| Field | Required recorded value |
| --- | --- |
| nativeSourceCommit | Exact full 40-character original native source commit |
| nativeLibrarySHA256 | SHA-256 of the exact library verified by the build runner |
| swiftSourceCommit | Exact full final Swift source commit used for compilation |
| toolchain | Actual selected Xcode/toolchain path or identity |
| swiftVersion | Actual output identifying the selected Swift compiler |

The executable records this runner-provided provenance and the input hash.
The separate runner must retain the build command/log and artifact verification;
a command-line declaration alone is not proof of which static library was linked.

For a result path ending in .json, a fresh sibling directory ending in
.source-checkpoints holds exact original operation archives and verified outcome
summaries. No mnemonic or authentication token is written there. Keep it with
the result, compiler log, executable log/exit status, source commit and artifact
receipt. A failure keeps the partial evidence, and never becomes PASS because a
compiler accepted the source. Synthetic native data is removed only after the
original owner drains and the runtime stops.
