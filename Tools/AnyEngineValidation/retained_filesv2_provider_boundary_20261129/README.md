# Retained FilesV2 quota: production-provider boundary

The retained operation uses the public production fileV2 fleet. Its account storage pool is supplied by that fleet; the evidence does not identify an Oracle-local quota setting that can safely be changed to grant more storage. The exact reason for the provider's zero grant remains unobserved: a subscription issue, missing access grant/registration, provider propagation or server defect cannot be distinguished from these client receipts.

This is a Git-only review of the original records. No quota request, upload, account operation, provider request, compiler or host command was run. Current quota is **unknown**.

## What was actually observed

The original successful job `job_2e0dd3b7de43` ran on 2026-11-28 from 17:49:43.715171 to 17:49:51.799631 UTC. Its sole storage request was local `GET http://127.0.0.1:59311/v1/account/limits`, returning HTTP 200:

```json
{"storage":{"limitBytes":0,"usageBytes":21070,"fetchedAt":"2026-11-28T17:49:48.30434928Z"},"sharedSpaces":{"limit":3,"fetchedAt":"2026-11-28T17:49:48.347664061Z"}}
```

The response is the original 164-byte blob `d82fcfb073c717797bb5c9d1f7729991d0e7ad6d`, SHA-256 `ea03c40c5ce5d619989ee2a415df94b96d89379dc58486df40f29dde50e99402`. The original succeeded/exit-zero/nontruncated job envelope, qualified stdout and 22,296-byte result are whole-hash joined in [REVIEW.json](REVIEW.json). The original producer is native84a/source1638/SDK750; this is not current native64/queue adoption.

The retained account, network, tech-space and owner membership matched. Both small files were durable; the 49,363-byte PNG and 8,388,608-byte large file remained cached and non-durable. Starting the native account could resume existing jobs, even though the controller issued no explicit create/upload/retry or redemption. Its zero invite count is not evidence that no invite was ever redeemed in the account's lifetime.

## Why this is a provider boundary

[config.original.yml](config.original.yml) names the retained [public production nodeconf](nodeconf.retained.yml). Its fileV2 peers are:

| Peer role | Configured addresses |
|---|---|
| fileV2 1 | `prod-any-sync-filenode2-1.anyclub.org:455`, `:1455`, QUIC `:5445` |
| fileV2 2 | `prod-any-sync-filenode2-2.anyclub.org:456`, `:1456`, QUIC `:5446` |

The same nodeconf names production coordinator and payment-processing hosts. No localhost/Oracle quota authority is named. This records the configured fleet; the public quota response does not identify which remote peer or resolved IP supplied it. No provider administrative ownership, subscription or grant-ledger record was inspected.

The SDK initializes its broker from `app.FileV2Peers` and the current network, then requests `SpaceInfo` for the account's tech space. It returns **AccountLimitBytes/AccountUsageBytes**, rather than a per-space allowance. The broker rejects a mismatched/missing result, a non-OK result or an OK response with a nil quota. Nonzero usage21,070 satisfies the account-pool predicate even when the account limit is zero.

The limits cache is keyed by network/account. Failed refreshes retain their previous value and fetchedAt. The observed fetchedAt was during the actual startup, so reusing the previous day's cached timestamp does not explain this particular zero. These facts rule out the specific inspected missing-result/default-zero path; they do not prove that the remote provider's own grant calculation was correct.

## Exact storage requirement for the retained pair

The earlier public quota-history receipt includes complete CAR size/hash records before and after its observation. These rows join to the same four file IDs and root CIDs in the later response. No CAR bytes were read for this review.

| File | Plaintext bytes | Recorded serialized CAR bytes | Retained custody |
|---|---:|---:|---|
| cloud-binary.bin | 8,192 | 8,421 | Durable |
| cloud-thumb.png | 12,420 | 12,649 | Durable |
| cloud-original.png | 49,363 | 49,596 | Cached, limited |
| cloud-large.bin | 8,388,608 | 8,389,979 | Cached, limited |

The two durable CARs sum to **21,070 bytes**, exactly the reported usage. The two pending CARs sum to **8,439,575 additional bytes**. Their plaintext sum8,437,971 is insufficient as the serialized upload requirement.

The upload source passes stored `h.Size()` as both broker `UploadRequestItem.Size` and verified receipt `ObjectSize`. With unchanged usage21,070, no concurrent charges and these exact two objects, the object-size total is **8,460,645 bytes**. Provider reservations or other accounting must still be respected.

This is a measured object-byte requirement, **not a successful quota-threshold experiment**. Only the two small durable files have prior acceptance here. No positive remaining-quota boundary was tested for the pending pair, and four-file cloud custody remains unaccepted.

## A real local configuration gap, with a limited remedy

The retained configuration has no `access.redeemUrl`. The held `ApplyAccessDefaults` source supplies `https://prod-any-invite.anytype.io` only for the embedded production network; a named nodeconf must explicitly name its invite service. The server's existing `POST /v1/account/access-code` requires that URL, a nonempty real code and the account signing key.

[config.redeem-route.candidate.yml](config.redeem-route.candidate.yml) appends only:

```yaml
access:
  redeemUrl: https://prod-any-invite.anytype.io
```

The 56-byte addition leaves every original network/P2P byte intact. [config-candidate-inverse.json](config-candidate-inverse.json) proves the complete inverse to the original195-byte configuration. The candidate is **not parsed, installed or executed**; the full configuration-load call chain was not expanded, and no live409 `access.disabled` response is claimed.

This candidate enables a route to a provider; it does not set quota. The route signs the purpose `any-invite/redeem`, owner identity, supplied code and timestamp, then sends provider `POST /redeem`. A provider accepted/already-redeemed answer is separate from a fresh numeric grant and successful storage. No valid code or grant receipt is present in the admitted evidence.

## Concrete next step

The owner needs an existing valid production access grant/code, or an authoritative production-provider correction of the grant mapping for the exact retained account/network. The public account/tech-space identifiers, fetchedAt, two durable roots, two limited roots and8,439,575-byte requirement are preserved in REVIEW.json for that request.

If a valid code exists, Root can prepare a distinct exact configuration/identity/resource-admitted operation using the existing signed redemption route. If the provider corrects the grant directly, Root can admit a single fresh numeric observation after that changed input. The ordinary server-enforced upload, signed custody receipt and independent-account readback still have to succeed. All native source, storage, memory, lifecycle and ownership gates remain in force.

No unchanged quota polling, local quota fabrication, size under-reporting, account reset, deletion, billing purchase or switch to an unrelated network is proposed.

## Provenance and completed source handoff

The complete prior source/evidence carrier is [9bd600b31b6625e6b1f6b373c20f0a42dc25da51](https://github.com/davidpovarsky/anytype-swift/tree/9bd600b31b6625e6b1f6b373c20f0a42dc25da51/Tools/AnyEngineValidation). REVIEW.json binds every whole primary/source input. The old history producer and later observer remain explicitly distinct; all raw nanosecond JSON stays in the original blobs.

The separate N64/shared108 publication was posted and exact-text read back on HQ51 story1220971553266295 and T2 story1220971521135431. [N64_HANDOFF.json](N64_HANDOFF.json) records that source-only handoff and the prior ambiguous transport failure/readback check. It grants no runtime or cache release.
