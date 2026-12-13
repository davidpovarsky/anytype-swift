# Future unified Native consumer: App, Bonjour and SQC

This branch merges App `a8fed5eafe7cf4095d087ed4ef913debdba51c3f`, the original Bonjour consumer `4728c190ce6372abf673cd24cdbaf3549c01c282`, and SQC `ab7b3e69e00ce8595e4287d3a8d09ce0b000a839` through real merge parents. The source product tree is `558adbab6781d80f3a4fd090500c0e4ae6bb8433`. Neither the current App branch nor the installed SDK/runtime is changed by this publication.

## Source conservation

The merges are clean. All eighteen Bonjour postimages are exact. Thirty-two of the thirty-three SQC postimages are exact; the Xcode project also retains the current App C++ settings. Replacing only the SQC TorahInspectorKit revision in that project restores the current App project exactly. Of forty-four current product/test/document postimages protected from the 3be-to-c821 and c821-to-a8fed waves, forty-two are exact; the remaining two are that project revision and the complete original registry plus the exact Bonjour appendix. The SDK58 application-source contract is unchanged (SHA256 `4a6dc172fc65283a612a69dcf854eede008534ebc353b38bf244a0ecae7a4994`).

## Native artifact required before adoption

The producer source is `de1ac2132439604a3e62fe141f8a1f781181afc5`, with 5,199 files and both Heart and Any. The published local producer is `ae8d17d5bb1bb06a54cf8f5c4bca466a7bade71b`. It must build the simulator and device libraries, retain all 377 original exports, and add `ServiceAccountGlobalP2PSet` and `MobileSetDiscoveryProxy`. The original header/preprocessor checks, actual symbols, both Swift discovery consumers and original gateway scopes remain mandatory. No artifact has been produced or installed for this branch. The existing Lib49d cannot compile or qualify these new consumers; its hashes and receipts must not be relabeled.

The SQC Libraryfile value `v0.51.15-nightly.20261211.1` is a source selection change, not evidence that the composed native runtime equals an upstream release tag. Any installation must bind the actual composed manifest, complete original libraries/headers/module maps, and the consumer environment selecting the unified runtime. A Heart-only library or a default Any artifact does not satisfy this branch.

## Dependency and acceptance boundaries

The App graph still names eighty packages but changes TorahInspectorKit from fc4b0aca to dca6d251 and Hanlin streaming-markdown from 3ab09992 to 20a6794a. The Hanlin module lock expands from nine to forty-six entries, including the original SQC swift-markdown update; UnifiedDocumentsMigration gains its three-entry lock. Full states and all changed module locks are recorded in SOURCE_INTEGRATION.json. Resolve and build acceptance for the current App graph cannot be copied to this graph. Prior DOCX, PDF, Core and asset results remain tied to their recorded sources, dependency closures and binaries until an explicit equivalence or new acceptance establishes applicability.

Original IPv4 DNS-SD browse/resolve/register behavior, session cancellation and restart require real iOS LAN acceptance for both engines. The old Any driver used IPv4 and no TXT payload; this branch does not claim unproved IPv6, TXT or interface-scope parity. Missing iOS host registration returns an error rather than a raw fallback. The existing Main multicast entitlement requirement and local-discovery release gate remain unchanged; no signing or TestFlight qualification is established by a source merge.
