# Exact 65bc consumer launch diagnosis

The original SDK run 46344236369, source 65bc46aa427e2b82852205678425ee80911728ec, failed the first English consumer launch after 30 seconds. Its actual command used file redirection, not either console option. The original command and its timeout remain failures.

The signed consumer was retained by that failed producer. Its 270,290,910-byte archive has SHA-256 66ff27b964d14ff03c95e2f1da269a330536d68f39a133233ef0965a8f15c5ab; its original manifest declares 1,224 files and 757,786,701 expanded bytes. It is explicitly not an admitted SDK distribution.

The diagnostic controller has two independently admitted phases:

1. Restore the exact signed wrapper with the existing original restore_consumer function, preserving its original provenance, membership, byte and mode gates, then verify the actual signature without re-signing.
2. Create one new owned simulator, invoke the original boot/install helpers and original bounded launch command, observe resource/file timing, and preserve launch OS logs. It invokes the original resource observation verifier. A late resource result is diagnostic evidence only and cannot replace the original launch error.

All imported original Python verifier bytes are source-bound to 65bc. The controller never changes a framework, native library, app, original acceptance condition, timeout or producer receipt. It preserves failures and shuts down only its newly created simulator. It does not delete existing devices or claim app UI, SDK, release, or TestFlight acceptance.

The source-only controller checkpoint is not a runtime result. Actual preparation and replay receipts are recorded separately.
