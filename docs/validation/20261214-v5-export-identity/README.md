# Exact native child identity in document export

## Product change

Native block identifiers are opaque UTF-8 identities. Swift String equality considers canonically equivalent Unicode equal, so a child edge using a decomposed identifier could previously attach a different composed-identifier body block to a footnote. The shared export snapshot now requires byte-exact child membership before either original PDF or DOCX writer constructs its footnote projection.

The existing duplicate-ID guard remains intact. No document or identifier is normalized or rewritten, and no native storage, permissions, Space, CRDT, renderer or export format changes.

## Source and regression

- Base: `d1ead333d19a2112133741fc80a56bdfc6f16f5c` (PR8).
- Product file: `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Export/PinkhaDocumentExportSnapshot.swift`.
- Product SHA-256: `06a76ac86cf7bac8d7a97f71c5bdd20feba93b23694399405a7061b29a962161`.
- New fixture: `PinkhaDocumentExportIdentityTests.swift`, unchanged between control and candidate.
- Fixture SHA-256: `f348e9dd508cc38923a2f00074dac2760647ffbf96e6c1fd7f1f7293d97306a3`.
- Original package and `TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea` pin retained.

Five regression methods cover both NFC/NFD alias directions, footnote projection, original DOCX and PDF rejection, and a valid decomposed identifier retaining original footnote ownership and provenance. The control executes the original product with only this new fixture added.

## Actual native results

New Mac1 (Apple M4, 32 GiB), original complete PinkhaKit package, `xcrun swift test --force-resolved-versions --skip-update --jobs 2`.

| Phase (UTC, 2026-12-14) | Actual result |
| --- | --- |
| Control, 16:37:58–16:38:52 | Swift exit 1; five methods, four failed methods / five failed assertions; valid exact-ID method passed |
| Candidate, 16:47:46–16:49:31 | Swift exit 0; all 13 selected methods passed, zero failures |
| Independent closure, 16:51:35 | Owned process group and source-path compiler/test processes absent; all 364 source hashes and dependency pin unchanged |

The candidate also runs eight unchanged original regressions: native note descendants, foreign/missing markers, split/merge/ambiguity, navigation/export restrictions, ordinary source anchors within notes, native PDF indentation in both directions and tagging paths, renumbering/Undo, and 1,100 blocks with 100 footnotes. The latter observed 0.134 seconds; this is a diagnostic observation, not a general speed claim.

The XCTest log is authoritative for these results. SwiftPM also emitted a separate Swift Testing XML file; it does not replace the XCTest method counts.

A pre-entry controller quoting error produced no Swift process and was corrected before the single candidate native execution. A failed account-local archive copy was retried using the same authenticated read route; no source or access configuration changed.

## Evidence and integration

Control log SHA-256: `c2ed8d890dc2fbbf462fd740ae3dafbee5e4ff0b245f5958bd3e24fd6c1e1abd`.

Candidate log SHA-256: `2105024a30d34605ba2152337ba8c47163eca66d06cea8b4fd8af1cb2d3611d3`.

Verified evidence packet on Mac1 and GCP: `export-identity-native-20261214.tar.gz`, 50,442 bytes, 14 members, SHA-256 `c061c9b4a03f57e9abf864e401a68b6cd977694c12d32d250a01586478124b7a`. GCP locator: `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/`. It retains both source manifests, raw logs, results, original baseline file, original dependency lock and closure receipt.

Prepared on `codex/chatgpt-wave15-v5-yael-export-20261214` for Shira's staged development integration after PR9. Full application, PDF copy/colors, mounted capture, physical device, Word and release acceptance remain separate.
