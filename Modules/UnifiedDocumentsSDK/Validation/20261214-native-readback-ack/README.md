# Exact native version required for readback acknowledgement

The legacy PATCH adapter must compare opaque native version tokens byte-for-byte before upgrading an accepted native receipt to `nativeReadbackVerified`. Swift String equality treats canonically equivalent Unicode as equal. The prior check therefore asserted readback verification for two distinct tokens accepted by the existing response contract.

The product change is one comparison in `ManagedDocumentsAdapter.apply`: compare UTF-8 sequences with `elementsEqual`. The original receipt remains accepted and retained. A mismatched token returns `nativeAccepted`, no observed editor version and no current snapshot. Exact matching tokens preserve verified readback. No schema, permission, native engine, journal, dispatch, retry or replay behavior changes.

## Public behavior proof

The new tests call the public `prepareTextEdit` and `apply` APIs using the existing internal `SDKFixtureBackend` seam. The fixture's optional receipt/readback version configuration defaults to the original behavior. Both cases assert one original write, retained receipt version bytes, operation/document identity and actual edited text.

| Input | Original product | Candidate |
| --- | --- | --- |
| Receipt `editor-é`, observed `editor-e\u{0301}` | Incorrect verified ACK/current snapshot; 3 failed assertions | Accepted receipt retained; no false readback proof |
| Identical decomposed opaque tokens | Passed | Passed |

Original baseline `dedfd95527eeea8331fd5a68e73b0801f7f6d544` plus the identical two regressions: 2 methods, 1 failed / 1 passed, 3 failed assertions; exit 1, 31.291 s including build, 2026-12-14 17:38:22–17:38:53 UTC.

Candidate: 4 methods passed, 0 failures; exit 0, 13.081 s including build, 17:41:29–17:41:42 UTC. In addition to the two new methods, the unchanged original field-patch preservation test and original uncertain-legacy-write/no-replay test passed. Those controls verify the specific acceptance and replay behavior surrounding the changed condition.

This is a contract-level SDK regression using the original test seam, not native HTTP/storage/three-app durable-ACK qualification. It does not close G3 or QL06 as a whole.

## Exact source and original graph

The baseline uses the full five-module graph from `dedfd955`, including the accepted PinkhaKit footnote hierarchy change. All 839 source inputs were checked before and after both phases. Only the intended adapter source changed between phases:

- Original adapter SHA256: `ec7e5d3756b343e18abd13b974d22e5ba5c2bf36c1805ad0180f239d026ba846`
- Candidate adapter SHA256: `d1bb77aa91e6d79522cf8a85188211fea4bca463ce0c2936a6bc18b53e6fe612`
- New fixture SHA256: `d1b1936a340f260bc4a268ff89f17b89d51f40c7f0017517d6eaee83cbce68af`

The initial source-preflight correctly rejected the still-warm bc8057 PinkhaFootnotes preimage before writing any package source or running a test. The original dedfd delta was then read and materialized only after validating the exact bc8057 preimage. The rejection remains recorded; it is not counted as a test run.

Apple Swift 6.4 on the replacement Mac1/macOS 27.2.1 used the existing private SwiftPM cache, scratch and original package. All three original checkouts remained clean and pinned: TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea, swift-crypto e8d6eba1fef23ae5b359c46b03f7d94be2f41fed and swift-asn1 811e7af3a1829600a9bc34e03ff70d2e849c28c7. Package.resolved SHA256 remains `cf02ed1d51c226915474abf22c3433ddf21ea31d5082652cad967cba3708d841`.

The exact commands and fresh resource observations are in the entry receipts. Each invocation used jobs1, force-resolved-versions, skip-update and a finite 300-second test limit. The existing mac-storage plan passed; direct SwiftPM uses an exclusive owner lock and private cache because that helper wraps xcodebuild.

## Closure and custody

At 17:44:15 UTC, baseline PID/group63667 and candidate65437 were absent and no build/test command with the owned workspace path remained. Future native allocation returned to zero; source, cache and both original test bundles were retained.

Complete archive: 29,270,397 bytes, SHA256 `3ed3b998652f2fc41a57b223057c42ac82d7bd6c6a0ec1f5cc9fd62bbbda86a0`.

- GCP: `/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/ack-readback/ack-readback-evidence.tar.gz`
- Mac1: `/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9/ack-readback-evidence.tar.gz`

The packet retains the complete baseline source packet, exact candidate adapter, original lock, both xctest bundles, raw logs and entry/result/source/closure records. Raw logs remain unchanged. No encrypted archive success is claimed while the existing shared Drive quota problem persists.

Noam / agent-1f52697d54344dd9aa6a7ca42e490a25, parent conversation conv-56df3cb99b3b4f8796b9573fc70be6d5. Delivery uses the normal Shira V5 development merge path; no release or signing action.
