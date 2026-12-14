# Exact opaque provenance equality — 14 December 2026

Owner: Noam, internal worker `/root/noam_documents` in Shira's V5 conversation
`conv-56df3cb99b3b4f8796b9573fc70be6d5`.
Base: `d1ead333d19a2112133741fc80a56bdfc6f16f5c` (Pinkha PR8).

## Product change

`UnifiedOpaquePayload.contractIdentifier` and
`UnifiedTorahSourceAnchor.namespace` are original opaque identities. Synthesized
Swift equality treated canonically equivalent Unicode spellings as equal even
when the stored UTF-8 bytes identified different producers or protocols. A
consumer using equality to deduplicate incoming envelopes could therefore
discard a different source.

The explicit equality implementations preserve exact UTF-8 identity. Schema,
payload bytes, annotation UUID and the original envelope/locator remain part of
comparison. No serialization, reference schema, native engine, journal, source
bytes, permissions, CRDT behavior or dependency pin changes. The optional proven
canonical-reference text retains its existing String value semantics.

## Actual regression and compatibility results

Both runs use the complete original Swift package graph, Apple Swift 6.4
(swiftlang-6.4.0.34.1), arm64 macOS 27.2.1 on the restored Mac1.
The same six new public-consumer tests are compiled and executed on both sides.

| Run | Original source file SHA-256 | Actual result |
| --- | --- | --- |
| Baseline PR8 + new tests | `4a6bfdfc10eac7bf2b9e24f9a100088f76eac6182e928fba39c94a7571c36c84` | Six methods executed; four methods failed with five assertions; two controls passed. Exit 1, 98.277 seconds, no timeout. |
| Candidate | `f011a452379f3347f4083bbdcb3a6e543f965c1da4be734abb7217d1205ae2a6` | Six new methods plus the existing Hanlin/Otzaria opaque round-trip method passed. Seven methods total, zero failures. Exit 0, 6.538 seconds, no timeout. |

Test source SHA-256:
`b83446805c6f03bc092fd6c6bf7031dc2b40f7cd486dc7b8a4381e7d9fa7ddd9`.
The exact commands and UTC times are in the original result files. XCTest emits
one-test and six-test summaries separately; repeated suite summaries are not
added together.

Postflight compared all 815 staged source/test files. Only the intended
`DocumentContract.swift` changed between runs. All three dependency checkouts
were clean and matched the original lock: TorahInspectorKit `fc4b0aca`,
swift-crypto 3.12.3 `e8d6eba1`, swift-asn1 1.7.6 `811e7af3`.
Both process IDs and process groups were absent; retained source and caches remain.
The source transfer first used system Python without tar filter support and failed
before extraction; the installed Python 3.12 completed the same verified archive.
Two postflight formatting/parser mistakes were corrected without rerunning tests
or changing product assertions; see the postflight notes.

## Scope and integration

This is public value/provenance behavior and package compilation, not native
signed-store, runtime rich-editor, three-application, full-app, simulator,
physical-device or release acceptance. Production capability flags are unchanged.

Shira will review/cherry-pick this normal descendant into
`codex/chatgpt-wave15-v5-shira-development-20261214`; the isolated worker branch
is `codex/chatgpt-wave15-v5-noam-ud-20261214`. No protected release branch is
modified by this handoff.

Original closed evidence archive: 50,164 bytes, SHA-256
`cf5cdc2566c3253a44202d6503ed0d1906391d19b7d30a76003494cede064c05`.
It is retained on Mac1 and copied back with an exact hash check to
`/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/ud-opaque-provenance-evidence.tar.gz`.

Raw compiler/XCTest logs retain their original ANSI formatting and whitespace.
Source, tests, documentation and JSON receipts pass the whitespace check; raw
logs are excluded from that formatting check so their recorded hashes remain exact.
