# Complete TaskStream namespace and input audit

The actual refusal is explained by one active mismatch: the bootstrap accepts `baseline-r2-*` while the exact current attempt is `baseline-r3-20261207-0620`. The complete controller and all original product inputs remain unchanged. This is a source audit, with no native acceptance or invocation authority.

| Binding | Expected | Actual | Result |
|---|---|---|---|
| Current attempt | baseline-r3-20261207-0620 | {"nativeSpec":"baseline-r3-20261207-0620","allocation":"baseline-r3-20261207-0620","launchSpec":"baseline-r3-20261207-0620","actualPayload":"baseline-r3-20261207-0620"} | MATCH |
| Controller attempt prefix | baseline-r3-[0-9]{8}-[0-9]{4} | baseline-r3-[0-9]{8}-[0-9]{4} | MATCH |
| Launcher attempt prefix | baseline-r3-[0-9]{8}-[0-9]{4} | baseline-r3-[0-9]{8}-[0-9]{4} | MATCH |
| Bootstrap attempt prefix | baseline-r3-[0-9]{8}-[0-9]{4} | baseline-r2-[0-9]{8}-[0-9]{4} | ACTIVE_MISMATCH_EXPLAINS_ACTUAL_REFUSAL |
| Supervisor attempt shape | Existing general safe-label grammar accepts current attempt and remains equality-bound to source spec/allocation | [a-z0-9][a-z0-9-]{1,55} | MATCH_WITH_EXACT_IDENTITY_BINDINGS |
| Mac control directory | /Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3 | {"controller":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","supervisor":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","bootstrap":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","cancel":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","closure":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","launcher":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","nativeSpec":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3","launchSpec":"/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3"} | MATCH |
| Mac workspace | /Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a | {"controller":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","supervisor":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","bootstrap":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","closure":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","launcher":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","nativeSpec":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a","launchSpec":"/Users/m1/builds/pinkha-next-task-stream-completion-r3-255b921a"} | MATCH |
| Inner receipt | /Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r3/evidence/baseline-r3-20261207-0620/receipt.json | All producers/readers derive control/evidence/current attempt/receipt.json | MATCH |
| Inner lease | /Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0620.json | Controller, supervisor and closure reader use identical attempt-derived prefix | MATCH |
| Supervisor lease | /Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r3-20261207-0620-supervisor.json | Supervisor and closure reader use identical attempt-derived prefix | MATCH |
| Cooperative cancellation path | /Users/m1/builds/pinkha-next-task-stream-controls-255b921a/baseline-r3-20261207-0620.cancel.json | Supervisor and cancellation reader share parent control root/current attempt suffix | MATCH |
| Mutable native lease phase | Actual final owned child label; original attempt only before any child | Both supervisor and closure reader compare exact owned-child suffix/final label | PRESERVED_ACTUAL_PRODUCER_SCHEMA |
| Current source | 808c5075ab260a57844ba2c5127c7e1299ec9ffe | Controller source assertion, all outer source literals, spec/allocation/payload match original baseline | MATCH_CANDIDATE_NOT_AUTHORIZED |
| Current controller | 17fc9241f0adbf86b3f39bd65f3db23abd9a5819c20ea63ebcd8c9dd98f49e40 | Native spec, supervisor/bootstrap/launcher constants, allocation, launch spec and payload match actual complete source hash | MATCH |
| Current outer code hashes | {"supervisor":"e17c93bfdcc0dd9c02f009eea34e8bd58f4159cdb730aebbd850c5378d6b79e2","bootstrap":"e2d2ab24aa2816b86a3aad5814c1622672033f063e0cd451510555c88895ddfd","cancel":"5da2440428b5d52a5013fb6744b7ba1ccd521f349ebc022e6015b4c15380743c","closure":"e31bdbf6d9e07b65134fd6aef72abac798633d9dddea44c58ff643bce7b2c809","launcher":"38d679be95b4bb6053a43dd5412e995e505a1f17d36f94d5b1693ab2a031928e"} | All exact launch-spec hash fields and launcher globals match complete files; bootstrap source itself still contains the active regex mismatch above | BYTE_BINDINGS_MATCH_LOGICAL_PREFIX_MISMATCH_RETAINED |
| GCP native spec input | /mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-outer-r4-manifest-keys/native-spec.json | /mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/native-outer-r4-manifest-keys/native-spec.json | PRESENT_EXACT_AFTER_SEPARATELY_RETAINED_LOCAL_COPY_FIX |
| Actual payload membership | 31 exact original input entries plus controller/spec/supervisor/allocation =35 | {"entries":35,"inputBytes":433929,"totalFileBytes":531172,"serializedBytes":714276,"serializedSHA256":"bc6232720dd66ec41f7520bccf84e9fa4917a760f133da631bf792084d49e07e"} | MATCH |
| Create-only state after refusal | No reuse of existing GCP phase; remote control/work/leases must be independently observed before any later proposal | {"gcpPhase":"Exists and is frozen in complete108-node custody","macControl":"True lstat FileNotFound","macWorkspace":"True lstat FileNotFound","newLeases":"Both true lstat FileNotFound","proof":"bb3032f371364e0f3f668ee65b68f7c9072204fc9e0a6f8f8e6d468a3b4a3351"} | NEW_GCP_ATTEMPT_REQUIRED_REMOTE_ABSENCE_OBSERVED |

## Every retained r2/R2 literal

| Component | Source location | Literal | Classification |
|---|---|---|---|
| controller | line 372 / load_accounting | `canonical-phase-accounting-r2.py` | EXACT_SHARED_ACCOUNTING_HELPER_VERSION_MUST_REMAIN |
| controller | line 373 / load_accounting | `inputs/canonical-phase-accounting-r2.py` | EXACT_SHARED_ACCOUNTING_HELPER_VERSION_MUST_REMAIN |
| controller | line 831 / protected_failure_snapshot | `/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a/baseline-r1-resolve-failure-r2-native-xattrs/complete-original-failure.tar.gz` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| nativeSpec | $.inputs[0].path | `canonical-phase-accounting-r2.py` | EXACT_SHARED_ACCOUNTING_HELPER_VERSION_MUST_REMAIN |
| nativeSpec | $.currentPackagePeerReview.path | `task-stream-research-package-review-r2.json` | IMMUTABLE_PREVIOUS_PACKAGE_SOURCE_REVIEW_MUST_REMAIN |
| nativeSpec | $.priorFailure.completeArchivePath | `/Users/m1/builds/pinkha-next-task-stream-failure-custody-255b921a/baseline-r1-resolve-failure-r2-native-xattrs/complete-original-failure.tar.gz` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| nativeSpec | $.previousControlOnlyRefusal.attempt | `baseline-r2-20261207-0540` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| bootstrap | line 46 / disk_admission | `inputs/canonical-phase-accounting-r2.py` | EXACT_SHARED_ACCOUNTING_HELPER_VERSION_MUST_REMAIN |
| bootstrap | line 109 / <top-level> | `baseline-r2-[0-9]{8}-[0-9]{4}` | ACTIVE_CURRENT_ATTEMPT_PREFIX_ERROR |
| launcher | line 250 / <top-level> | `task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/complete-control-only-custody-proof.json` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| launcher | line 252 / <top-level> | `/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/root-control-only-refusal-disposition-r1.json` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| launcher | line 256 / <top-level> | `task-stream-research-package-review-r2.json` | IMMUTABLE_PREVIOUS_PACKAGE_SOURCE_REVIEW_MUST_REMAIN |
| launchSpec | $.reviewInputs.control-refusal.path | `/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/complete-control-only-custody-proof.json` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| launchSpec | $.reviewInputs.control-refusal-root-disposition.path | `/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-completion-preclaim/baseline-r2-control-refusal-custody-r1/root-control-only-refusal-disposition-r1.json` | PROTECTED_HISTORICAL_FAILURE_OR_CUSTODY_EVIDENCE_MUST_REMAIN |
| launchSpec | $.reviewInputs.package.path | `/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-research-package-review-r2.json` | IMMUTABLE_PREVIOUS_PACKAGE_SOURCE_REVIEW_MUST_REMAIN |
## Complete 35-member payload

| Payload path | Bytes | SHA256 |
|---|---:|---|
| inputs/canonical-phase-accounting-r2.py | 6408 | 77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6 |
| inputs/canonical-phase-proof-inputs/legacy-native03-current-closure.json | 7494 | 736b12c745016f95dfab3ec91c0d23b5861fd6a53a745a2a668fbf5db3e7ed02 |
| inputs/canonical-phase-proof-inputs/legacy-primary.json | 29808 | e7bf5b30044e114eae4efb441f86daa0adecd12a3ee721030c661b9f405e4448 |
| inputs/canonical-phase-proof-inputs/root-cold-r4-receipt.json | 11508 | 5e74175d5a92828b1b988b3cc2b7d06807564d0d457ab43d10fc930c434a6415 |
| inputs/original-Package.resolved | 685 | 8f47affd0c0481dd482300ccb21a63430b804601556215eab1ef22d8b2d2e5ba |
| inputs/original-blobs/1066477df6395743ac8e101785a02a0bd3037a81 | 631 | 4a50f634be9f799b90a1980376d4398bb8db88b2e16a2d89fe15ff1c6300479b |
| inputs/original-blobs/273c5bab6d45c91a3cd8eec1551cb7e9917e6ae9 | 199 | 3b2407db8541e3bf837ef3a3898ea26d8bf0378e3a415d02a19723d9344d24c6 |
| inputs/original-blobs/3167c53fef26408ecc55991fd2e78777ed418840 | 994 | d28ae15ce917f24bc4cfd8452e582dfcc904f7d03184229dfc46da6d9abcd3bd |
| inputs/original-blobs/38ce35bd0af1c400d8adeb7e399f6c3f27853c38 | 648 | 99e3e7ccf1cd0b5d57022ce6b866344fbca4e5fd12e94ca47ea7a7529d6f36d3 |
| inputs/original-blobs/5ac4082cf85dfeeb7343ad4847e1d580dd5be413 | 173 | 53e7f449b2dde0778b683ac5aaac30a523900d60b1335d4a8d7ce2227d582618 |
| inputs/original-blobs/6f798ba674ff9a1e2c1899a20fd40056bffe428b | 3992 | 39ffed877e98f3d86d5ff97758e7196cb51c5d0c9523665026e45c0ec129f876 |
| inputs/original-blobs/7d1b66203b1d35e12533651f243fbcd942f6f135 | 4107 | 3dcaffe452ec0127d792c1ca038a11d3dadd51cda97c4ac56baa232a7ed7737c |
| inputs/original-blobs/7d1de13ee796ccb727e08e473df02223da3387a9 | 583 | 33d958a4c223b0aa849ab3043d7d4c132efba009b3c1a279e606eb5c82c41c41 |
| inputs/original-blobs/9877b9f625fceeb3eaebd74f5b17e3af37daba3c | 3482 | 18c29ecb4190bf09e8c2ff75d46928610fd08e6fd594908fb2d7026ca6e3ef83 |
| inputs/original-blobs/bd8829126c51ebed4f9ad88c3daf2373a4c270c7 | 5035 | 72e4c95551f7468abbd16e3728e8492ed520c0b2d634142885a0d386a7c4889f |
| inputs/original-blobs/cba64fc41e3009888c55021abc251dede890bd84 | 1251 | 3fbe7e378cb9c7d9c4b9839af5965f2a3df4561e2f01068d69b6e7908d4fdfa5 |
| inputs/original-blobs/d0795f9a938054f643db83d7fdc065bde28a0088 | 19642 | 60855bf987f6ee752f496ff079aea8de5c69c2eb72b63ec30683a3b36f8b1ecb |
| inputs/original-blobs/d2c5640db8a4230dc75422ab9f89f0e96c3bd7e0 | 2638 | d7237b6274be25c4f0650749556c5cd3a77379af479cc4c688ce302a2d978c32 |
| inputs/original-blobs/e7b4c60556b7ebbb78890771cabd24d174008e71 | 11041 | ad32d49880a9f0c7161484986dee26a52b5797f0ab727087344f17095eb28fb1 |
| inputs/original-blobs/eaaf440b0d88403efc714bada433a02a39a35989 | 423 | e53691ca4b7af6d2f96fcb63e9cfe993cacaacd131c1754f4c8940a7adf813bd |
| inputs/original-blobs/f5d71d98b79174c6067f7913de5f3f14bac123c9 | 461 | ee682c29c4541c30111aad1c4c84fa6e74ccd7e418d357006fc5bc7865201448 |
| inputs/original-dependency-manifest.json | 146493 | a923380033cf801c9b66fecab0c4f13e1ee34e22f432d0430c01bf7c8736da40 |
| inputs/prior-failure/complete-manifest.json | 133570 | 9d4aecc838d6aaed04c119b0aacc9fa6fad35e550afbb1200af3531879f84cbc |
| inputs/prior-failure/independent-proof.json | 10575 | b1c4065b0912f48de5fea8a739316ca8c16ab22f67dbdd58012b804b26c0fe3b |
| inputs/prior-failure/root-disposition.json | 5923 | 33e700f23c850b9d66c86d469613f84d7d83df1b94097ae8f20aa4a8a937d886 |
| inputs/prior-native-proposal.json | 6216 | 76ae56aecfa351181770f14b323b8c2e42442dd9354a12e0733cfec8198c074e |
| inputs/prior-whole-package-command.py | 3943 | 8d3552abc385747c32a8568fc6e04e6d3196d42e9d8f506f8520c55a10430ff9 |
| inputs/prior-whole-package-receipt.json | 1607 | 906f0482c45e2758fccbcd06c4e62384f21114ee45d76f76c006313c9c48b6a2 |
| inputs/research-fixture-review.json | 4547 | 8da6992d259654237960011fbc263d47392a7718321e3be3770e58c20c99b498 |
| inputs/root-source-review.json | 942 | b15b92af8197fa210f440e72187c5c6d028c449f5604204ee05b72d38a0f2ee7 |
| inputs/whole-original-package.json | 8910 | 40a7511763bd571023532eb65db8f84483290818ce1c2ba4c2a1e5961dca3255 |
| native-spec.json | 12113 | 2e255c2c021b6c977d5d0a59691a390fa62ea83d0220f86aa20d884737b49ac9 |
| remote_supervisor.py | 19258 | e17c93bfdcc0dd9c02f009eea34e8bd58f4159cdb730aebbd850c5378d6b79e2 |
| root-allocation.json | 982 | 380b8d04ba38b4e1ad0ade7d26acdd3a7527534d949db30c3da78631655e9481 |
| run_original_task_stream_baseline.py | 64890 | 17fc9241f0adbf86b3f39bd65f3db23abd9a5819c20ea63ebcd8c9dd98f49e40 |

The 31 input entries remain 433,929 bytes in their original order. The payload contains 531,172 decoded file bytes and serializes to 714,276 bytes (SHA256 bc6232720dd66ec41f7520bccf84e9fa4917a760f133da631bf792084d49e07e). The existing GCP attempt is retained and cannot be reused. The independent read observed the Mac control directory, workspace and both new leases genuinely absent with lstat; it observed the bootstrap PID/group absent and three own locks free. Old raw pending67fe remains unchanged and counted.
