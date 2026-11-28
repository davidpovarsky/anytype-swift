# Retained FilesV2 quota: actual fresh zero-grant observation

## Result

One unchanged, reviewed observer ran on the retained Alice account and completed successfully. Job `job_2e0dd3b7de43` ran from **2026-11-28 17:49:43.715171 UTC** to **17:49:51.799631 UTC** (8.08 seconds, exit 0). It started one qualified native84a process, dispatched exactly one `GET /v1/account/limits`, requested its normal service shutdown, and proved the owned group absent. There were no forced-cleanup signals or completion errors.

The actual storage answer was fetched at **2026-11-28T17:49:48.30434928Z**, after this startup and before the one response completed:

| Response field | Exact observed value |
| --- | --- |
| storage.limitBytes | 0 |
| storage.usageBytes | 21070 |
| reported remaining bytes | 0 |
| sharedSpaces.limit | 3 |
| sharedSpaces.fetchedAt | 2026-11-28T17:49:48.347664061Z |

This is a fresh file-node account-pool answer. It closes the stale-cache explanation for this particular answer. It does not establish why the provider grants zero or change the provider's policy.

## Files and existing work

The original 49,363-byte PNG and 8,388,608-byte file remained cached, non-durable and `limited`. Their combined logical size is 8,437,971 bytes. The previously accepted 8,192-byte file and 12,420-byte thumbnail remained durable, with the original file IDs, root CIDs and thumbnail association intact.

Ordinary startup was explicitly allowed to reset or resume the existing jobs. Both sets of job observations occurred **after startup**. The PNG's first observed status omitted an attempts field; its final status reported attempts=1. The large file reported attempts=1 in both observations. These observations do not establish every intervening transition or attribute every store write.

The controller made no account/file creation, explicit upload/retry, redemption, payment, role or invite request. No cloud recovery, new payload-download/hash proof or full cloud custody is claimed.

## Exact execution and closure

The unchanged controller is Git `6e67a50ff6ac34e6f63275703da2fd24d368c269`, 44,159 bytes, SHA256 `5f5cb79e5bb303a18b55cb1c04b2b049af0075ce7f119d2a69674b6c13b88692`. Its plan is Git `4ec900dbf8bb878eb0e19ce3c69b23bc75946a89`, 8,525 bytes, SHA256 `b231fa2f6fc13261e352bb525a693e2a00a36f8c08dd566e175af7876646689d`. Both remain verbatim in the predecessor's `retained_cloud_quota_source_followup_20261128/planned-not-run` directory; that historical label is preserved.

The original launcher, original preparation receipts and derivation are retained in `controls/`. The caller pinned source preparation `fbced3fb6a9d3160eb8e9b53412744f3e7e8d7a90b52e89ba7ced9328f08e9a2` and launcher `a1a488f1ab59e258fb15710131f84d3ae6ce22e8ffbb4f4cf9aa5ae4c097ae7d`.

The actual primary is `actual/result.json`: 22,296 bytes, SHA256 `0389f0112ffe998a0daad677011def6171f456d91a52c8b58c870905b40eff72`. Qualified original stdout and the terminal notification are retained separately. Four bounded initial health attempts had no complete response; all **13 complete raw responses** from the remaining 13 attempts are retained (4,305 bytes total). The single quota response is `actual/responses/011.json`, 164 bytes, SHA256 `ea03c40c5ce5d619989ee2a415df94b96d89379dc58486df40f29dde50e99402`.

Independent NOATIME/NOFOLLOW readback joined the primary to stdout and every complete response to its declared size/hash. Exact nanosecond integers are preserved in the raw originals. The independent freshness comparison uses lossless integer values, recorded as decimal strings in `INDEPENDENT_READBACK.json`.

## Authority, source and resource boundary

This used the existing qualified **source1638 / SDK750 / native84a** product. The complete source, native bytes and non-access metadata, public controls, retained account-directory identity and raw responses passed the controller's final audits. Native executable atime is reported separately as ordinary execution access.

The original admission remained ROOT 2,281,701,376 bytes, DEV 570,425,344 bytes and available memory 2 GiB; live floors remained ROOT 2 GiB and DEV 512 MiB. At controller completion, observed free space was ROOT 2,962,661,376 bytes and DEV 7,065,096,192 bytes. These are dated observations, not a new runtime grant.

The sole native service exited 0. Its owned graceful SIGTERM intent is recorded separately from the owner's empty forced-cleanup signal list. The exact operational log remains at `/mnt/development/projects/evidence/pinkha-n-retained-cloud-quota-20261128-attempt1/alice-quota/original.log`, SHA256 `dde02b34398029cfdb7b47d608a9ec397dfccebb1042e49bdac76326622f75ac`; this carrier does not copy its payload.

No compiler, old accepted test replay, native64 adoption or queue-patch integration occurred. The independently passed queue component remains a separate source/product qualification.

## Next boundary

The same owner account needs a provider-issued valid storage grant/access code or authoritative provider correction before another quota experiment is justified. No credential was invented or redeemed, and no local quota value was changed. Further cloud acceptance still needs real progress and byte/custody evidence for the two pending files. A repeated unchanged GET is not a recovery step.

This commit adds only this evidence prefix to the owned branch, with sole parent `48114daa96dcca96d17de3a0ec0dd4588e9edab1`. It preserves all earlier source, tests, maps, guards and historical evidence.
