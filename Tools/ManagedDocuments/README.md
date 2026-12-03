# Isolated managed documents: paired-client spike

Status: EXPERIMENT ONLY. Not connected to Pinkha's editor, authentication, native object store, AnySync, Apple App Group or shipping app. Do not deploy or use existing personal Spaces.

One source, not a duplicated implementation:
https://github.com/davidpovarsky/notebook-hebrew/tree/a3e1c9e5a51934dfdc7a19f4a70d5d3add522205/Experiments/ManagedDocuments
SharedDocumentKit.swift Git blob 035f99b9ffc57ca8a189f602d3505f5a40d3b9f4; SHA-256 c741a84129b3f83efb27242913801b194f8be5b1ec9438a64439327ef08d15fc.

Use the pinned files through existing authorized Git access (do not copy the implementation into product source or add a second sync engine). Set NOTEBOOK_SPIKE to the absolute path of that exact checkout's Experiments/ManagedDocuments folder. From Tools/ManagedDocuments, in a private temporary scratch directory on Linux:

    swiftc -swift-version 6 "$NOTEBOOK_SPIKE/SharedDocumentKit.swift" "$NOTEBOOK_SPIKE/Probe.swift" -o /tmp/nb-probe
    swiftc -swift-version 6 "$NOTEBOOK_SPIKE/SharedDocumentKit.swift" PinkhaProbe.swift -o /tmp/pinkha-probe
    python3 paired_acceptance.py /tmp/nb-probe /tmp/pinkha-probe "$NOTEBOOK_SPIKE/SharedDocumentKit.swift"

Actual 2026-11-30 run: Swift 6.2.1 x86_64 Linux sandbox; 3/3 new paired-client controls passed. Two distinct compiled programs exchanged a single Markdown/AsciiDoc file with exact plaintext bytes, edited in both directions, and rejected a competing stale write. Original Notebook-only controls 8/8 separately passed; not 11 native app tests.
PinkhaProbe.swift SHA-256 4d5b8259b26b25aa4ae78861856fe0ce14b25bfcaaebfbad6070d09753339671
paired_acceptance.py SHA-256 e61eb1058badb532e9678e83fa88e859f477394f628fa9f40498c7006e2b46d9

Production continuation: use the original AnyEditorDocumentStore authenticated workspace/lease and CAS/readback API; do not silently replace whole rich-block objects from Markdown. Verify the exact pinned native SDK and explicit new managed plaintext class, dataset allowlist, create/derive/replay and authorized server readback on synthetic Spaces. The retained inspected SDK checkout eb32b03f4e7549a8e5859529955e4592b2d12129 has PlaintextSpec but registers only payloads.ChangeType. Public CreateObjectOpts has no plaintext flag. That is not proof of the current release pin. Do not alter encrypted Spaces or strip signatures/auth/TLS; no runtime encryption changes yet. App Group local authorization and cross-device sync are distinct acceptance gates. No attachment/AnyBlock conversion, native Apple or real user/app test completed. Live remote disk capacity blocked heavy builds. Asana task: https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221023840458267
