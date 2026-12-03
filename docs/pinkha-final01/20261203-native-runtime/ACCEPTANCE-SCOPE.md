# Native49d Apple acceptance

The source leaf `5bb472148373a018774353314f5766e899c2e014` is based on verified product source `dfed8b31e11e0358d8199032fb2fc2fc14a541ac`. It extends the existing Runtime3 denied-read coverage to the actual unified build without changing the assertions. The bounded probes use the original native framework and original generated Swift/Protobuf code.

## Actual completed acceptance

| Acceptance | Observed result | Receipt |
| --- | --- | --- |
| ARM64 Simulator and Device links, Debug and Release | Four actual links passed; all 11 required native entry symbols present in every executable | abi-link-r1/result.json and defined-symbols.json |
| Mach-O platform and SDK | Correct IOS or IOSSIMULATOR; minimum iOS 18.4, SDK 27.0 | abi-link-r1/platforms.json |
| Simulator execution of the production Any version bridge | Debug and Release both passed exact version equality | abi-link-r1/simulator-version.json |
| Original Runtime3 XCTest cases | Three passed, zero failures, zero skips | runtime3-acceptance/xcresult-summary.json and xcresult-tests.json |
| Actual unified HTTP capability denial coverage | Four missing-token routes observed returning 403; unchanged wrong-token and shutdown assertions also passed | runtime3-acceptance/http-denied-read-metrics.json and tests.log |
| Original generated Heart AppGetVersion invocation | Actual Protobuf→Invocation→gomobile→Heart call passed; exact Heart and Any profiles matched | generated-invocation-r1/result.json and execute.log |
| Consumer native runtime ownership | The generated invocation executable imports the existing ProtobufMessages framework and defines no duplicate native runtime symbols | generated-invocation-r1/dynamic-dependencies.log and defined-symbols.log |
| Product application, physical-device execution and document/account operation acceptance | Separate gates; no completion claim from this lane | product owners and original acceptance tasks |

Runtime3 completed at **2026-12-03 22:59:57 UTC**. The lifecycle test took 0.643 seconds and exercised authenticated health/auth reads, unauthorized control rejection, single ownership, graceful stop/reopen, generation/token replacement, refusal of stale owners, emergency stop/restart drain and repeated stop. The invalid-configuration and wrong-build cases also passed. Apple's actual xcresult independently reports 3 passed, 0 failed and 0 skipped.

The generated version invocation completed at **2026-12-03 23:02:14 UTC**. It uses `ClientCommands.appGetVersion().invoke()` from the unchanged generated API and unchanged Invocation pipeline. Heart returned `pinkha-dual-runtime-v1-49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35`. Any returned the exact qualified v0.5.0-pinkha.dual.1 profile with commit 8fbd1e819fb132ac0e0a848d2ddf5c5714189b81 and build date 2026-11-28. This is a read-only version invocation; it does not qualify native account/document operations.

## Original artifact and dependency authority

Original producer run: **46315551122**. Complete source manifest: `49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35`. Framework archive SHA-256: `3651d9300744dd5a005f9a0b22576cf4e90628eb7f2d71245f29f0bc840113d1`. Both original ARM64 native slices were verified before use. No native producer or full application build was repeated.

The original producer entry and unchanged production bridge were linked with actual Apple Swift 6.4 and Xcode 27.0. Their initial compiler warnings are preserved verbatim; subsequent Mach-O inspection and Simulator execution confirm the intended iOS platforms. The optional original-entry branch in the first link probe was not executed.

The actual release lock selects ASN.1 **1.7.4 / 917b472dbe53ba699cbb0495f9a95a084bc6364d**, swift-crypto **3.12.3 / e8d6eba1fef23ae5b359c46b03f7d94be2f41fed** and swift-protobuf **1.32.0 / c6fe6442e6a64250495669325044052e113e990c**. Runtime3 used those exact pins; its lock SHA-256 remained `4ebe498bf5b3442c91fdadbdcd33a5e8dd2da008489617676ffae2213a4db230` throughout. The earlier unconstrained ASN.1 1.7.6 observation is preserved separately.

The full build log and complete xcresult are retained on Mac1 and backed up to the matching Google evidence directory. Archive hashes and every xcresult member hash are in runtime3-acceptance/archive-manifest.json; restoration verification is recorded separately. Historical ABI receipts retain their original checkpoint NOT_RUN fields; the later Runtime3 and generated invocation receipts provide the completed results.

Owner: PINKHA-FINAL-01 / pinkha-final01-native. Conversation: conv-14d4cf73eea7407b9bd686f968c96633.
