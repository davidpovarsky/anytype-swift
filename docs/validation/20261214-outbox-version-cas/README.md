# Preserve the queued intention's exact native version

## Product correction

The public offline queue captures an original native snapshot and later checks it before its first write. Swift String equality accepts canonically equivalent Unicode spellings. The previous guard could therefore accept a current version token with different UTF-8 bytes, prepare the edit from that newer snapshot, and send a different compare-and-swap precondition from the one captured in the user's intention.

This change compares the current and captured native version tokens byte-for-byte using UTF8View.elementsEqual. It changes one condition in the captured branch of the existing drain implementation. The original protected outbox, permissions, network/owner checks, raw responses, attempted-write reconciliation, terminal conflict behavior, receipts, schema, and replay policy are unchanged. A mismatched token now records the existing conflict and retains the original intention before any request is attempted.

## Public behavior evidence

The new regression uses the original fixture backend, adapter, enqueue, targeted drain, and protected journal. The captured token is decomposed editor-e+U0301 and the current token is precomposed editor-U00E9; the object and native block contents remain identical. An explicit control establishes canonical String equivalence and different UTF-8 bytes.

On the unmodified product, the changed-token method failed with nine assertions: the queue sent one write, acknowledged it, retained nativeAccepted state and an attempted request/receipt, and changed the document. The exact-byte control passed. These are actual public behavior failures, not an assertion about the new comparison's implementation.

After the one-line correction, the same regression passes: conflict, zero writes, no attempted request or native receipt, all four original raw responses and the exact intended text/version retained, and no replay on a second drain. The exact-byte control still dispatches and acknowledges once with the original precondition bytes.

Five existing tests additionally verify cold reopening of the protected journal, current-session reacquisition before first dispatch, uncertain legacy writes without replay, signed reconciliation with the original CAS after restart, and retention for explicit host rebase.

| Phase | Actual result | Source |
| --- | --- | --- |
| Baseline 19:46:37–19:46:50 UTC | 1 PASS / 1 expected FAIL; nine failed assertions | Original five-module graph9287 plus the test-only overlay |
| Candidate 19:59:22–19:59:28 UTC | 7 PASS / 0 FAIL / 0 SKIP | Same graph and identical test fixture, plus the one-line guard |
| Independent baseline closure 19:54:14 UTC | All38 original identities/groups absent; source/pins exact | Baseline binary retained separately |
| Independent candidate closure 20:00:43 UTC | All29 original identities/groups absent; source/pins exact | Candidate binary retained separately |

The entry gate remeasured actual capacity. A prior read-only observation showed two external Apple phases and less available RAM; by the actual candidate entry those groups had ended, no live leases were observed, and 26,683,097,088 bytes were available at pressure level1. The gate retained the known root qualification and unresolved Calendar forecasts. No original resource limit was lowered.

## Source, original mechanisms, and retained evidence

Source base: 9287c39ff7c877a079b5d1f85b06dd173aff47e1, which includes the original Rich12 producer and the already accepted identity/readback fixes. Both source manifests explicitly identify the test overlay; the candidate additionally identifies the sole product overlay. All863 manifest files and original pins were checked before and after execution.

Pins are TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea, swift-crypto e8d6eba1fef23ae5b359c46b03f7d94be2f41fed, and swift-asn1 811e7af3a1829600a9bc34e03ff70d2e849c28c7. The existing SDK SwiftPM workspace, private scratch/download cache, owner lock, original package, original fixture backend, and original protected journal are used. Jobs1, the2GiB process budget, finite300s bound, and exact process-identity/group checks are retained.

QUALIFICATION.json contains the exact selected test names, log/binary digests, timings, source overlays, archive details, and source review. Raw receipts, failed baseline logs, candidate logs, complete manifests, source-stage records, resource observations, and actual runner/reader sources are preserved under raw. Raw compiler output is retained byte-for-byte.

The native packet contains both retained XCTest bundles, the complete candidate source graph, raw receipts, and a verified member manifest. It is retained at:

/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/outbox-version-cas/outbox-cas-native-evidence.tar.gz

Bytes29552360; SHA256 7dfdc1461eeb408be5e33798711f54f033db8ead732b86d9a3a63d1e986429cd. Mac and GCP copies match. The original baseline source archive is retained beside it as outbox-cas-baseline-source.tar.gz, SHA2563476999ac8cbdedde390b3b5eff3b5a918f7fec9a39ecf8fae51553fb2d45fd0. No cloud archive-upload success is claimed.

## Integration and limits

Shira accepted original Rich12 in normal development merge5b61f33b8f74a27fed9ae891040bfc57d51aecdd, above the current Ruby tooling and DOCX changes. This CAS fix is delivered for a normal merge into that development branch. The next focused post-merge qualification must use that complete current graph; the earlier9287 test result is not transferred to the changed PinkhaKit dependency.

This evidence accepts the described SDK component behavior. It does not claim application UI, all three consumers, broad Quality Lab completion, signing, release, or TestFlight acceptance.
