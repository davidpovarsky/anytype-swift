# Native source-v1 slices and actual macOS source acceptance

This immutable packet records Swift source 3254551d600d767570d9710750da13fc45a3ce51,
native 061dde6aa875bd275e1f45ce0763bee6de0d59b1, and the exact original source-v1
runtime profile. Product paths, SHA-256 values and native build receipts are in
product-index.json.

Both original native slices built successfully with one original Go runtime.
The simulator slice has build/ABI/source evidence only; no source-v1 iOS runtime
acceptance is claimed. The macOS slice then passed five new real native source
checks through the public Host/Unified SDK, in 11.803959 seconds. Compilation took
330.817736 seconds with Xcode 27 / Swift 6.4. The manifest floor remains macOS 14;
execution on macOS 27 does not qualify every older OS.

The checks cover signed source creation and exact retry/common UTF-8 identity,
local adoption distinct from signed ACK, historical source operation/CAS after a
later generic native edit, 65,537-byte native attachment retry/readback, and
sequential stop/start of the original owner using its native journal. The same
OS process hosts that final stop/start. Actual separate-process recovery remains
a different pending gate. The previous six-check SDK probe was not rerun.

The packet retains the actual SwiftPM-generated lock, compiler log, resource
samples, input, native build receipts, native acceptance receipt and exact
synthetic source operation checkpoints. The full original native engine log is
retained on Mac at the indexed path/hash; the bounded publication packet includes
its exact final PASS line. Nothing is substituted for native execution.

The actual generated source-probe Package.resolved is also committed at its
consumer path without hand editing. This does not change accepted production
Swift source. Frozen profile selection is
PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-source-v1 and
AnyEmbeddedBuild.pinkhaUnifiedManagedSourceV1. Install only the appropriate
platform's exact original Lib.xcframework under
Dependencies/ManagedSourceMiddleware, never the earlier d527 artifact or a
second AnyLib. The macOS archive preserves the five recorded framework symlinks.

Original local artifacts are retained. Encrypted-archive upload is pending;
no additional upload was attempted for this publication after the coordinator's
reported quota failures. Genuine original editor compilation, UI acceptance,
three signed hosts, device testing and coordinated PRO-03 product acceptance
remain separate gates.
