# Public SDK result construction — native XCTest receipt

Source: `8af5eeae65852c5529d859bc2accba524fd09369` (sole parent `5a499a0e653172cad326719190f6037acc604c06`).

This evidence records only the two newly added ordinary-import `PublicResultConstructionTests` methods. Both started and passed exactly once on Mac1 at 2026-12-03 22:48:24 UTC, with zero failures/skips and xctest exit 0. Compiler and test process groups closed. All 13 actual SDK production sources, the exact fixture, and the frozen original dependency artifacts were verified before and after execution. No extracted DTO module, mock SDK, or changed assertion was used.

The SDK was compiled using Apple Swift 6.4 against frozen original PinkhaAnyHost, PinkhaAnyEngine, PinkhaAnyIntegration, PinkhaKit, TorahInspectorCore and Crypto artifacts. This is a public API/value-construction qualification; it is not acceptance of a new fc4/Provenance provider composition, native Store behavior, UIKit, three applications, Simulator/Device, or a release artifact. The original focused 22 tests at 5a499 were not replayed or reattributed to this source.

The initial controller's 30-second compile deadline expired before any test ran. Its failure record is preserved in the proof. A subsequent bounded full-module compile succeeded without source changes. The two genuine XCTest methods then ran using the resulting SDK library.

Files:

- `RUNTIME-QUALIFICATION.json`: exact source, method names, artifact hashes, scope and terminal result.
- `runtime-proof.zip`: complete 42-member evidence packet, including the exact 13 SDK sources, fixture, source/dependency manifests, executed controllers/commands, compiler output, raw XCTest output and the initial failed phase. Its internal manifest verifies all included files. Compiled SDK/dependency binaries remain in the original recorded Mac1 paths; their hashes are included.
- `COPY-RECEIPT.json`: verified Mac1-to-Google custody receipt.

Proof ZIP: 51,793 bytes; SHA-256 `b8b850362fce1e6cc497c77298daa60ba6b3b1f12d74bab55f59b86a4e0feac8`.
Qualification JSON SHA-256: `3c35074a6323c8c368f2e7fb50585e8a6a1a9b46cd7c2354419beeaf304cfa03`.
Raw XCTest output: 1,315 bytes; SHA-256 `32f5ad22db18b29d750ed5d3ee6e8dae88d89a15713486eb6b9a7d14c742426c`.

Original producer ownership and coherent provider publication remain PRO-02. This follow-up changes evidence files only.
