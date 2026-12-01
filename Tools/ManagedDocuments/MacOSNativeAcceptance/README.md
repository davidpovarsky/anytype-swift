# Original native macOS SDK acceptance

This disposable executable imports public SDK/runtime/host products. It creates one original AnyEmbeddedRuntime and borrows one AnyApplicationSession at a time. It verifies real managed native creation, Hebrew bytes, stable identity, CAS, signed mutation ACKs, metadata/tags, a valid PDF with exact byte/digest readback, history, trash/query/restore, same-account native stop/start, typed reconciliation and idempotent creation replay.

The source has no NativeApp, UIKit, Hanlin, mock server or replacement store dependency. It is a headless runtime check, not macOS editor acceptance or a multi-application/device test. Recovery material remains in memory. The synthetic account journal and data are removed only after the original session drains and runtime stops.

Use an isolated full original product source checkout with the exact d527 macOS Lib.xcframework installed in its ManagedMiddleware location, PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1, and a fresh JSON evidence path under /Users/m1/validation. Preserve compile logs, source commit, artifact receipt and the actual executable exit code. Run via the authorized Mac build/storage router. A PASS from fixture-only Swift package tests does not qualify this native path.

The initial manifest deployment floor is macOS 14, matching the inspected Foundation-only graph. Compiler or platform constraints must be recorded and the explicit floor updated if the real build requires a newer version. Running on the build Mac does not prove operation on every supported OS version.
