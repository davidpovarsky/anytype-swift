# Native49d ABI and simulator identity acceptance

Source leaf: `5bb472148373a018774353314f5766e899c2e014`, based on the verified product source `dfed8b31e11e0358d8199032fb2fc2fc14a541ac`.

The original producer run is **46315551122**. Its complete native source manifest is `49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35`. The original framework archive and both installed ARM64 libraries were verified by SHA-256 before use. No native producer or application build was repeated.

## Observed results

| Acceptance | Result | Evidence |
| --- | --- | --- |
| Debug and Release ARM64 simulator link | PASS, two actual linked executables | abi-link-r1/result.json |
| Debug and Release ARM64 device link | PASS, two actual linked executables | abi-link-r1/result.json |
| All 11 required original exported entry symbols | PASS in all four executables | abi-link-r1/defined-symbols.json |
| Mach-O platform, deployment target and SDK | IOS or IOSSIMULATOR as appropriate; minOS 18.4, SDK 27.0 | abi-link-r1/platforms.json |
| Actual simulator execution through the production Any bridge | PASS in Debug and Release: exact Any runtime profile equality | abi-link-r1/simulator-version.json |
| Original Runtime3 lifecycle and control tests | NOT_RUN at this receipt checkpoint; separate job started afterward | separate runtime acceptance required |
| Generated Protobuf operation invocation | NOT_RUN | no operation fixture executed |
| Product application acceptance and physical device execution | NOT_RUN | separate product gates |

The link ran on Mac1 with the actual Apple Swift 6.4 compiler and Xcode 27.0 SDK. Four link commands returned zero between 22:24:41 and 22:25:22 UTC on 2026-12-03. Their compiler warnings are retained verbatim. The subsequent Mach-O inspection confirms the intended iOS platforms, and both simulator executables ran successfully at 22:40 UTC.

The exact Swift entry literal was extracted from the original producer source without executing that producer. The production bridge was unchanged. The probe's default invocation only checks the real Any version via that bridge; it does not start a runtime, open an account or dispatch a data operation. The optional original-entry branch was linked and **was not executed**. Device link success does not establish physical-device execution.

## Dependency lock

An unconstrained package discovery selected ASN.1 1.7.6. That observation is preserved in runtime-resolved-observed-1.7.6.json. The actual release product lock was read from Mac2 and selects ASN.1 1.7.4 / 917b472dbe53ba699cbb0495f9a95a084bc6364d, swift-crypto 3.12.3 / e8d6eba1fef23ae5b359c46b03f7d94be2f41fed, and swift-protobuf 1.32.0 / c6fe6442e6a64250495669325044052e113e990c. The isolated Runtime3 fixture uses those exact pins. The release lock and product manifests were not modified.

Owner: PINKHA-FINAL-01 / pinkha-final01-native. Conversation: conv-14d4cf73eea7407b9bd686f968c96633.
