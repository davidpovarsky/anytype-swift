# Aggregate fixture: original S2 path correction after R8

Status: **SOURCE_ONLY; NOT_COMPILED; NOT_RUN**. This child changes only the selected fixture's carrier construction and adds an immediate actual-S2 precondition. It does not qualify the aggregate method or replace the retained R8 failure.

## Exact scope

Parent: `5b676f3c823041a48c46f0e2d3695b52e78d6e6a`.

Only the following existing subtest changes:

```text
./internal/object
^TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals$/^aggregate-causal-prefix-budget-includes-prospective-candidate$
```

The original fixture, capture/sign/ingest helpers, size-charge helper, imports, every other subtest and top-level method, all production bodies and all ten workspace/module locks remain byte-identical. No compiler, formatter, Go command, test, service, controller or Apple action was run to prepare this correction.

The parent two-layer DAG design remains in `AGGREGATE-DAG-FIXTURE.md`. This document supersedes only that parent's high-entropy carrier construction for this successor; its lineage and earlier R5 failure remain retained. The previously reported 25 passing methods are reused only and are not attributed to this child.

## Retained actual R8 failure

The root-owned attempt executed exact parent 5b with input SHA-256 `1b60e5363ed3e5274fd4a0b63999b51b7fcd3f8e1729bc0a86a3178c837eb93d` and runner SHA-256 `24e81e9718993215151714538e6fb274103b8df847ee2063f03ed55373caf979`.

The selected child failed after 0.99 seconds at parent test line 549: the actual large signed carrier had zero additional S2 decoded-buffer charge. This was not a timeout. The first signed sibling layer had not reached its ingest call. The original seed/epoch setup had already occurred, so the attempt is not described as mutation-free.

The three original evidence leaves were read and rehashed in place, without modification:

| Leaf under `/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202/native-r8/` | Bytes | SHA-256 |
| --- | ---: | --- |
| `result.json` | 8371 | `2055cef0eb308ebcef5bc6f5059d3a06e8c6f8b213c4b05f6ad4f38eda8432dc` |
| `01-sdk-aggregate-budget-only-result.json` | 3396 | `d6cb199fa029b556b9f0b76d11329ee9106b8f761ed3f76f8a7ffa1480c4e593` |
| `01-sdk-aggregate-budget-only.log` | 1176 | `86d287cce1ebc965f7e39155fe34ff56dbfcb4fb5a19589e8e3aaf36c1f86b03` |

The result records source and all ten locks unchanged. Its original owned-group drain is complete, with the parent reaped, no remaining members and no termination action. This source task did not inspect or manipulate that process.

## Exact cause in the original encoder

The pinned SDK declares `github.com/anyproto/any-store/v2 v2.5.0`. The qualified cache's original `anyenc/value.go` implements `MarshalCompressed` at lines 390–425. It runs S2, then at lines 412–420 deliberately returns the plain TypeObject representation when compressed bytes plus their header are not smaller. Its original `compression_type_test.go`, lines 99–126, explicitly covers incompressible input remaining plain.

The parent carrier was base64 of 45,000 distinct deterministic digest bytes. That high-entropy source was correctly kept plain in the actual R8 attempt. A large body alone does not prove that the S2 path was exercised.

This is compatible with the managed plaintext class. The original native codec calls `root.MarshalCompressed`; the original ChangeBuilder with `Unencrypted: true` signs and carries those bytes unchanged. Compression and native encryption are different layers. Changing the root class, adding encryption, fabricating a compressed frame, changing a codec global or altering the original charge would be unnecessary and would change the gate's meaning.

Read-only callee witnesses:

| Original source | Relevant lines | Whole-file SHA-256 |
| --- | --- | --- |
| Cached `github.com/anyproto/any-store/v2@v2.5.0/anyenc/value.go` | 390–425; fallback 412–420 | `2ead392d20ad1c2260795d37121100f1fc9876c872efc84c058393b8b0939922` |
| Cached `github.com/anyproto/any-store/v2@v2.5.0/anyenc/compression_type_test.go` | 99–126 | `a672bbdb0c9df56ef65d4d65dce441a9fe04b23895db31c26ce215ce00f82f51` |
| SDK `internal/nativewire/wire.go` | original `Codec.Encode` and `MarshalCompressed` call | `dab8fa188d13fbe1629c1213198ca404f3c7fbcaf90c04ffd8a85feadb97a21c` |
| `sync/commonspace/object/tree/objecttree/changebuilder.go` | 227–293; plaintext body 242–243; signing 256–285 | `b473107b7a6c514cae9034f4b9593698e312e9c1b553860304a3177f20d8a57b` |
| SDK `internal/object/structural_payload_bound.go` | 23–42 | `50a1f871d7f6efbf140c6c34252efa7f96664dc37a5a7638bfcea5d3d30e68aa` |
| SDK `internal/object/torah_quote_projection.go` | 264–279 and original aggregate traversal | `30f2cecdb3126de47611ec5f6a5b7512f40271778b0852f7f8844c2235e78748` |

The adjacent source receipt retains exact absolute cache paths, byte counts and source excerpts. These are source witnesses, not an independently rerun codec cohort.

## Minimal fixture change

Generate 11,250 deterministic digest bytes with the existing loop, base64-encode them into one 15,000-byte UTF-8 chunk, then repeat the chunk four times. The carrier remains exactly 60,000 bytes and passes the unchanged original source grammar.

The chunk length is divisible by three. The original compound JSON serializes the byte carrier as base64; this alignment preserves four equal 20,000-byte encoded segments in that JSON. Thus the fixture supplies genuinely compressible ordinary DATA while leaving the original encoder in control of whether to use S2.

Immediately after each large candidate is encoded, signed and unmarshalled with original CID/signature verification, the existing charge helper must report a positive actual S2 decoded increment. That helper reports such an increment only when the original payload has the actual S2 marker and the original bounded admission succeeds. The parent's later aggregate S2-positive assertion remains unchanged.

No compressed header or codec buffer is manually assembled. No native record, parent position, sequence, prepared receipt, journal entry or ACK is synthesized. No encryption key, source identity or permission changes.

## Preserved authoritative checks

The existing finite arithmetic still delegates every real payload charge to `structuralHistoryPayloadCharge`. It selects N and M from actual signed sizes; no observed counts or charge values are assumed in advance. It retains N <= 32, M <= 32 and N+M <= 64, two original AddRawChanges batches, original ColdRestore, complete current reads, one birth per operation and all losing duplicates.

After ingest, the original complete history must reproduce the selected raw/decrypted/codec totals exactly. The original 8 MiB history accounting, fewer-than-256 record assertion and maximum 32 parents remain intact.

The current complete read must succeed. Then the actual final local Prepare must return exactly `structural.ErrLimit`, with a nil receipt, no original journal reservation, unchanged append count/heads and an equal complete read afterward. The prospective total must exceed the unchanged 64 MiB aggregate bound, while subtracting only actual repeated decoded-buffer increments would leave it below that bound. This decoded distinction is retained, not replaced by a weaker total-size assertion.

The original four-minute context, aggregate visits and all production limits remain unchanged. No measured performance improvement or passing result is claimed.

## Next separately admitted action

Root reviews the full patch and source/callee receipt, then may admit one fresh attempt of this existing selected child using the original qualified workspace/cache/race recipe. No other passing method needs a replay for this carrier-only change. A new actual result, unchanged-source/lock check and root review are required before any aggregate qualification.
