# Collected-source titles and visible-title search

## Qualified source

Production commit: `7ac1c971566d351d8294696b73ae5feb5682e0aa`.
Test-only baseline: `95e9b4fd3ba0e410ef133a108d8310d9c8eaf3de`.
Both commits use the original PinkhaKit package and its unchanged TorahInspectorCore dependency at `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

Collected-source titles now use the existing TorahAssociationDisplayFormatter. This brings the basket, study board and comparison titles into agreement with the existing canonical-source presentation. The existing source picker uses that formatter as well. Board search includes the displayed Hebrew and English titles while retaining canonical references, raw provider labels, groups and retained excerpts. An empty query preserves native order without adding display-formatting work to the search predicate.

Custom display labels remain searchable. A missing localized label falls back through the original formatter; this change does not invent Hebrew source names, alter source identity or replace the provider payload. Storage, repository contracts, native write ownership and the shared formatter implementation are unchanged.

## Actual native execution

On 2026-12-04, Apple Swift 6.4.2 on arm64 macOS executed only the three new methods in PinkhaCollectedSourceTitleTests, using the full original package with one build job.

| Source | UTC execution window | Observed result |
| --- | --- | --- |
| Test-only baseline 95e9b4fd | 16:37:16–16:38:22 | Three methods executed; six assertion failures reproduced the original title/search defects. |
| Corrected source 7ac1c971 | 16:38:23–16:38:27 | Three methods passed, zero failures. |

The test file was byte-identical in both runs. Each run bound 195 consumer/dependency/App-source inputs and verified that they were unchanged after execution. The original dependency remained clean at fc4b0aca. The corrected source checkout remained clean.

The new methods verify:

- A captured, already accepted Sefaria Bavli-range fixture receives the shared Hebrew daf/amud formatting, and the displayed title is searchable.
- A custom source label is used and searchable in either locale, while canonical-reference search and native source order remain available.
- Missing language labels use verified existing labels or the canonical fallback without changing the stored reference or payload.

Previously accepted formatter and research-board methods were not selected again. The accepted fixture was reused without another provider request.

The exact changed App view also passed `swiftc -frontend -parse` separately at 16:38:27 UTC. This is syntax evidence, not whole-App typechecking, mounted UI acceptance, original native storage acceptance or a device release gate.

## Exact changed source hashes

| Path | SHA256 |
| --- | --- |
| Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchModels.swift | 9c9470046fcd5def001be29142148fbeaabbd168ef0e15566b7e18ba26e0d371 |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift | c098cfd2e93a73b82d7360deffce2a9b11c531b5e962ff1bfc066eb0831f6c92 |
| Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaCollectedSourceTitleTests.swift | 27872e22e1331c03b75235b948bdcd669b9cb34a760deaf213ac30d558d5e39f |

## Retained receipts

The original logs, input manifests and receipts are retained in the project’s private evidence stores, with a verified second host copy. This public receipt contains no private logs or host paths.

| Evidence | SHA256 |
| --- | --- |
| Baseline input manifest | 23279e00c90a66ea4ed1255909e17e9a9a4726365aa48eb6d3c74c4c897f2082 |
| Baseline log | fbd98f23da8546c86bda4ca8adfb1438c2a98287a34b60e50848af7585d776a2 |
| Baseline receipt | 75b5c74cb60323659fccfae6d0fec956a815a1d2aca5615b2bc41e9ec2b1355f |
| Corrected input manifest | 89166e601c7073d504d5bb3b0c000725f35ee7e84252335dc444cb7eefd284fa |
| Corrected log | 1af3cbb2d355483a1f52aa43d04c7d8dca1d947105774d32ec9555e936d79043 |
| Corrected receipt | c732376a5da9b23d4c1b55516cb8824f80a2967021926a469a30a91082112a4c |
| App syntax receipt | 9de64e16fdaf37d7a27131514843a7272495616c9f9becf88e70ce235beda03e |
| Nine-member evidence bundle, 24,913 bytes | 2c3351838f61b0be45fb7137c0d170dc6bc0f3b61e166039905662d82650249e |

IDEA04 remains open for its wider document/app style settings and original application acceptance.
