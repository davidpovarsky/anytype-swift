# Explicit comparison edition choices

## Source and behavior

Qualified production commit: `986bedd7a4696a0ff9614a133b9e337ccf3d6f76`.
Parent dependency: `7ac1c971566d351d8294696b73ae5feb5682e0aa`, the separately qualified collected-source title change.

Previously, each comparison menu displayed only a reference title. Two collected editions of the same reference therefore looked identical at the point of selection. Each pane now opens a native searchable choice sheet. Rows display the existing reference title, captured edition title, provider, known license, topic and a preview of the retained excerpt. The selected capture is marked explicitly.

Selection remains the original capture UUID, including when multiple editions or excerpts share a canonical reference. Search covers existing visible titles, both original language labels, canonical reference, captured edition, provider, topic and excerpt. Empty search retains native basket order. A missing captured edition title is shown explicitly; an opaque edition ID is never parsed or promoted to a title.

The comparison header and combined accessibility labels include edition information. Reference and edition titles have no imposed line limit in the choice rows. Canceling the sheet does not change selection.

This is a read-only consumer change. It adds no provider request, version-list API, index, retained text permission or persistence. The original comparison pane, repository, per-pane generation handling, scroll behavior and exact-edition navigation remain unchanged. The existing view suffix beginning at `private func pane` through the original load/navigation methods was preserved. The existing Anytype synchronized Sources group includes the new App file without a project-file modification.

## Actual native qualification

On 2026-12-04 from 16:46:40 to 16:47:25 UTC, Apple Swift 6.4.2 on arm64 macOS compiled the full original PinkhaKit package and executed only four new PinkhaSourceComparisonChoiceTests methods with one build job. All four passed, zero failures.

The methods cover:

- Distinct capture UUIDs and original attribution for two actual captured Sefaria editions of Genesis 1:26.
- Edition/reference search, no matching results, empty-query native order and preserved capture identity.
- Missing or blank captured edition titles without inference from a nonempty original edition ID.
- Custom display labels remaining searchable alongside actual edition names, canonical references and topics.

The run bound 198 source inputs, unchanged before and after execution. The consumer checkout and the original TorahInspectorCore dependency remained clean; the dependency was `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

Both changed App views separately passed `swiftc -frontend -parse` at the exact qualified hashes. Component tests and syntax do not establish mounted sheet interaction, VoiceOver behavior, device layout, original native persistence or whole-App typechecking. Those acceptance gates remain open.

Existing comparison-pane, repository and formatter suites were not selected again.

## Reused original provider fixtures

The accepted fixtures were read unchanged without another provider request:

| Fixture | Existing Git blob |
| --- | --- |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Fixtures/PinkhaSefariaGenesis126Miqra20261204.json | a3399221283f939f40ad29db4c2711af6d63af6e |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Fixtures/PinkhaSefariaGenesis126Taamei20261204.json | 906862301103ec747142d406df8b15a2784f7b2e |

These preserve the captured titles “Miqra according to the Masorah” and “Tanach with Ta'amei Hamikra,” and their original licenses CC-BY-SA and Public Domain. The new tests qualify the choice consumer; the earlier provider and repository acceptance retains its separate receipts.

## Exact source hashes

| Path | SHA256 |
| --- | --- |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonView.swift | fe4328313f10127f91cbf0c755710360c1526b3448e705b559ed47684c3639c4 |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaSourceComparisonChoiceView.swift | b428ffd9ad0eea3c0c9d7d050c089ca858167806696ce804c671cc8d5094c97b |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaSourceComparisonChoice.swift | 5725714a4ae943e691e016dad8b19202d7b1e0fc2e48313bc4795a6da9cb5e67 |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaSourceComparisonChoiceTests.swift | 97c0647fcc908e455b5c2e39aaf017034e938cd9e94a34241f4cfa8d8ec3c75d |

## Retained evidence

Original logs and manifests are held in the private project evidence stores, with a verified second host copy. No private logs or host paths are included here.

| Evidence | SHA256 |
| --- | --- |
| Native input manifest | 99b1bf1e68112f0ed7b9c0a54473f7993411c500b24cb4842f3f2f51fee0d23d |
| Native test log | 1db63fe0a123f25769f6b012b511ce84bb93666ef3433874017cdbf3f2baa141 |
| Native receipt | 259e2d76d1005c2120b5d218c721ca6d2211310bd57c9cbaf9a70a9035659a74 |
| Two-file App syntax receipt | 1e11b8020e602c890748a75f5c5c7a98f2ce13d6df31cc4594ddbebf832c66b6 |
| Seven-member evidence bundle, 13,771 bytes | aa5fea613e46569a0ef8d9b2c76faa2ca4963fd194ce17daa934cf6be1b0bf21 |

The wider two-column comparison and original application acceptance remain open.
