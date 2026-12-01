# Original native document recovery across real process exit

Status: new acceptance source only; NOT_RUN. A successful compilation alone does
not satisfy this gate.

This target closes a specific gap in the earlier macOS native/source probes:
those deliberately exercised stop/start within one OS process. Here the driver
launches the exact executable twice, waits for and reaps the first PID before the
second spawn, and checks the native receipts against both real process IDs.

The first process creates a synthetic original native account and Space, saves
its recovery material through the existing AnyManagedKeychainIdentityRecovery,
and writes one source-v1 document. It persists the original serialized operation
before dispatch, then retains its actual historical signed receipt. A later
native text edit and a binary attachment make stale replay observable. The
original owner drains, journal closes, runtime stops and the process exits.

The second process starts a fresh native owner over the same original database.
It restores the same identity from the protected provider, authenticates through
the original native control operation with the original derivation index1, and
recovers the exact original source operation without replacing its ID, capture
or CAS. It verifies the historical signed result, stable logical/native identity,
later text and exact asset bytes. Only after acceptance does it tombstone that
synthetic provider record and remove that synthetic account's original journal
and native directory.

## Identity and data boundary

The provider service/namespace are unique to the fresh test UUID. There is no
mnemonic, authentication token or signing key in the command line, environment,
continuity JSON, log interpolation or receipt. The recovery material exists only
in memory, the original protected provider and the original native runtime.

This uses the provider's app-private access group in the same signed host.
It does not prove shared access among three signed bundles, iCloud replication,
a physical device, account-loss recovery, production onboarding UI, a remote ACK
or PRO-03 three-application acceptance. The original provider returns only
protectedProviderReadback.

The nonsecret continuity files are synthetic driver evidence, not a production
import journal or second authoritative document database. Native recovery is
performed against the original persisted engine state. On failure that state,
the original journal and unique provider record remain available for diagnosis;
cleanup must target only the recorded synthetic account and service.

A Keychain entitlement, locked-provider or signing failure is a real failed or
blocked gate. Do not replace the provider with plaintext storage, a fake
in-memory service, relaxed entitlements or a default recovery phrase. The sole
Apple owner reuses the existing authorized signing/Keychain setup and records
the observed outcome.

## Exact build inputs

Use the qualified original source-v1 native successor061dde6aa875bd275e1f45ce0763bee6de0d59b1
for this exact driver, never the older d527 artifact. A later native successor
requires an explicit driver/provenance update. The source
Host first discovers source capability at /v1/pinkha/capabilities, so bound-only
advertisement from the pre-production bf7729 candidate is insufficient.

Build the executable product unified-documents-macos-process from this package
with PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-source-v1. The public runtime case must be
AnyEmbeddedBuild.pinkhaUnifiedManagedSourceV1, selected by the new profile tied to
manifestbb18b8efe025eb47360d02f53ab2446fd5f708c1f63930452d6fcc46c876035a.
Use the separate Dependencies/ManagedSourceMiddleware/Lib.xcframework and keep
the one shared original Lib/ProtobufMessages closure; old d527 inputs are unchanged. The tool imports Foundation/Security
products only, and has no Pinkha UI, AppDelegate or second engine bootstrap.
The package floor is macOS14, matching the existing headless source probe;
record the actual compiler, SDK and observed OS.

The sole Apple runner verifies exact source/export/native library inputs,
compiles/signs the executable through the existing authorized pipeline and
retains the build log, executable hash and signing/artifact evidence. This
driver does not build, sign, unlock the Keychain or change host settings.

Runner input JSON has nativeSourceCommit, nativeLibrarySHA256, swiftSourceCommit,
toolchain and swiftVersion. These describe a separately verified build; they
are not themselves proof of linked bytes. Pin the JSON hash and executable hash
when invoking run_two_processes.py.

## Invocation

Use a fresh direct child of /Users/m1/validation with basename
pro02-process- followed by a UUID. Its parent must already exist. The native
process creates that directory with0700 protection. The driver creates a fresh
sibling .runner evidence directory and never replaces an existing run.

Supply --executable, --executable-sha256, --runner-input,
--runner-input-sha256 and --root. Each phase has a bounded timeout,240seconds by
default. On timeout the driver terminates only the freshly created recorded
child process group; that outcome remains FAIL, with retained native evidence.

The combined RESULT.json is PASS only when both distinct processes actually
succeed with the same pinned source/artifact/input, account/document identity
and original operation bytes. No prior unchanged source, peer, CRUD or UI suite
is selected by this target.
