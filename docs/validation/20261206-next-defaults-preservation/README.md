# Original defaults: preserve saved data when encoding fails

Task: Asana 1221197367702031. Conversation conv-255b921ab603498188a57fe1ea49dfdb. Agent agent-3f0aa566e5f5467cb3a39b8f30884658. Run chat-f5a7a372d31b4181a25a185af4a8ccc8.

## Product change

The original `UserDefaultStorage` assigned the new value to its cache before attempting JSON encoding. A failed encoding then passed nil to UserDefaults, removing the previously saved bytes. `UserDefaultByAppGroupStorage` passed the same failed optional result to both original storage domains, removing both values and potentially the only legacy migration source.

The change is confined to the two original wrappers. An unsuccessful non-nil encoding returns before changing cached or persisted state. Successful writes keep the original schema, keys, lock and order. Explicit optional nil still clears the intended value and both App Group migration domains. The original fallback/migration getter is unchanged. A rejected write never restores a stale instance's cache over a newer durable value.

Original baseline: d89d9a59cd70f61a084fd7f722d82583a8ea9c35, on qualified product base 54e41cf4aaa38d81a1c7d9899634e5a265ef66f6.
Product candidate: bbb9a08f715870d02a0e612f4711e8d4a6cac4e0.
Branch: codex/chatgpt-wave15-next-defaults-preservation-20261206.

## Actual native results

| Gate | Original source | Actual result | Finished UTC |
| --- | --- | --- | --- |
| Baseline R1, full AnytypeCore, 8 selected XCTest methods | d89d9a5; wrappers unchanged | 2 PASS / 6 FAIL, exit 65 | 2026-12-06 03:00:45 |
| Candidate R2, same original package and identical 8 fixture bodies | bbb9a08 | 8 PASS / 0 FAIL / 0 SKIP, exit 0 | 2026-12-06 03:10:45 |
| R3, separately compiled consumer of the actual dynamic AnytypeCore library | bbb9a08 runtime bytes | Compile 0; writer and fresh reader both 0 | 2026-12-06 03:15:42 |

The eight XCTest methods cover real JSONEncoder failure for nonfinite numbers and Foundation Date, exact cache/raw-byte/fresh-wrapper retention, both App Group domains, preservation of the legacy-only migration source, explicit nil removal, same-instance concurrent writes and a stale wrapper versus a newer successful writer. Every fixture byte is unchanged between R1 and R2: SHA256 6c59a4ba3566e90ea6a7c8d6cc430ab1ef0f8f27e083d7b0dec2b6615eb829b4. Baseline failures were not annotated as expected failures.

Both package runs used the original complete AnytypeCore, Logger and AppTarget source graph with the original three consumed dependency revisions. All 63 source inputs and all dependency identities were unchanged during each run. No tests, product declarations or package manifests were replaced. Actual destination was the original arm64 Mac Catalyst scheme on Mac1, Xcode 27.0 build 27A266a. No simulator was booted. Full commands, observed destinations, capacity admissions, runtime test trees and before/after identities are retained.

## Real process reopen

R3 is a separate proof, not two additional XCTest cases and not App acceptance. A small validation consumer imports the original complete dynamic AnytypeCore package. It does not copy either wrapper. The same real Swift 6.4 compiler and Mac Catalyst target compiled and linked it against the original candidate products:

- AnytypeCore runtime SHA256 3f05b9a44ad57b325167d13b3ef32d32d54aede5a625b9ddafc989da1f272861.
- Logger runtime SHA256 f508efcc13d45dbcc54f454f9030ca8dcd14474d0cf2e009947ddd495f6a80b5.
- Validation executable SHA256 afc75305f82c0c454b42ecbed7371f15c206ada9545365f3bbc620a6501462a2.

Writer PID 5413 saved valid values through the original wrappers, recorded exact bytes, verified a real JSONEncoder rejection, attempted the rejected writes and verified unchanged cached and persisted values. Independently launched reader PID 5414 asserted it was a different process, read exactly the same standard/group/mirror bytes and decoded the original values through fresh original wrappers. It then removed only its three UUID-scoped synthetic keys. Both processes returned 0. All source and runtime product hashes remained unchanged.

This proves normal process reopen after an encoding failure. It does not establish crash/power-loss persistence, App lifecycle, SDK integration, cross-process compare-and-swap or coherent caches across different wrapper instances. The original explicit warning that the cached wrapper is unsuitable for extension sharing remains in place. Successful cross-process writing semantics and error-reporting APIs are unchanged.

## Sealed evidence

All packets are under `/Users/m1/builds/pinkha-next-255b921a/defaults-preservation-evidence`. Every regular file's bytes and SHA256, and each symlink target, were checked by reading the completed archive. Each packet has lowercase `manifest.json`; the cold packet refers to the exact framework closure in the candidate packet.

| Packet | Bytes | SHA256 |
| --- | ---: | --- |
| original-cohort-baseline8-r1-catalyst.tar.gz | 121794792 | 5cecd625f2dda1aed169ebc20980e28ce17ee7853525f43d74d484df9efd8fe6 |
| original-cohort-baseline8-r1-runtime-sidecar.tar.gz | 3810630 | 8cb2a1bf5d39d529ed34211f9136383a3a2c1cb644459373c7fe4d515a2851bb |
| original-cohort-candidate8-r2-catalyst.tar.gz | 11218771 | 545acfc4a2dddbb9e184f9780a314f12b24ac7c44fc38c72ad5eae7202edef4a |
| original-core-cold-reopen-r3.tar.gz | 56790 | d7cd72da6ed3d5cd148fc297a6889c3aeec554d779b6de4061e5b6ee12cdcafe |

The baseline packet retains the real failing full xcresult and native log. The baseline sidecar seals its original Logger runtime dependency; no baseline bytes were overwritten after the initial receipt. Candidate and cold proof retain their full result/log/source/compiled binaries. Closed earlier URL and Quick Capture cohorts were sealed before the exclusively owned cache4ee was reused. Root's Atomic cache157 and all foreign workspaces, processes, leases and simulators were untouched.

The generated original three-pin `Modules/AnytypeCore/Package.resolved` is preserved here as `original-consumed-package.resolved`, byte-for-byte SHA256 2f954cde7171de1a6db214e26feda761e986ac0e07b39f9ec2809a99dc30cbfd. Each consumed revision matches the original full App lock (SHA256 3c30632004f2af9072f76d4cd8b4344a811027e8670cd2b6c500fc2c52d80cc9). This is an evidence mapping, not a dependency upgrade or new product manifest. The generated untracked working copy was removed only after all native gates and packets were sealed.

## Ownership and acceptance boundary

Fresh Asana engine C/E/parent and SDK-owner records, Development Heartbeat, GitHub and bounded exact-path server inspections cleared only these two original wrapper paths plus their new original-package tests. Existing Heart/Any/Go/Journal/SDK/full App producers remain reserved. Current original cd58 generator delivery was read as historical source custody, not a release of the original producer.

Root independently reviewed the two-wrapper source diff CLEAR. This bounded encoding-preservation defect is qualified by the actual original-package gate and the separate original-library process proof. Parent engine, App, migration/offline and full product acceptance remain open according to their own gates.
