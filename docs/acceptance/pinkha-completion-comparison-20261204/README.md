# IDEA09: two real Sefaria editions retained for Research replay

## Result and scope

The missing replayable two-edition fixture is present. On 2026-12-04 the unchanged original Anytype Sefaria provider opened **two editions of Genesis 1:26 from the same provider**. One new native capture method passed, followed by one new offline method in the existing PinkhaResearchRepositoryTests class. Product code remains unchanged.

The repository change is limited to that existing test file, two JSON fixtures in the already admitted Authoring/Fixtures resource directory, and this evidence. Scoped Asana child: 1221156413475478; IDEA09 parent: 1219882510891343; coordination journal: 1221170360846664.

Original native baseline: 8389cbebd5813efce28ede7d2d779d43f9f0b31c. Any publication-base advance is qualified in publication-base-qualification.json; raw native receipts retain their original baseline and are not rewritten.

## Actual editions, text and attribution

| Field | Miqra edition | Ta'amei edition |
| --- | --- | --- |
| Returned version title | Miqra according to the Masorah | Tanach with Ta'amei Hamikra |
| Returned Hebrew title | מקרא על פי המסורה | תנ״ך מלווה בטעמי מקרא |
| Returned license label | CC-BY-SA | Public Domain |
| Raw language / actual language / family | he / he / hebrew | he / he / hebrew |
| Direction | rtl | rtl |
| Text UTF-8 SHA-256 | 1b155366c63cdc18823e88ee73b06bb118f4a678141b8edf88e0a52fc97e1943 | 51e1585e76b5861b65d4ca1a7d2b19e2955f9226b8806ad36f449a1d5227ccc9 |
| Fixture SHA-256 | d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114 | f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f |

The public source provider is [Sefaria](https://www.sefaria.org/Genesis.1.26). Actual text URLs are retained verbatim in the fixtures and HTTP receipt. They select the exact Hebrew edition, with fill_in_missing_segments=0 and return_format=text_only.

The provider's original versionSource attribution remains in the full payloads:

- Miqra: [Hebrew Wikisource, User:Dovi / מקרא על פי המסורה](https://he.wikisource.org/wiki/%D7%9E%D7%A9%D7%AA%D7%9E%D7%A9:Dovi/%D7%9E%D7%A7%D7%A8%D7%90_%D7%A2%D7%9C_%D7%A4%D7%99_%D7%94%D7%9E%D7%A1%D7%95%D7%A8%D7%94). The returned CC-BY-SA label, version notes and attribution links are preserved. No license version is inferred.
- Ta'amei: [Tanach.us original source](http://www.tanach.us/Tanach.xml), with the returned Public Domain label.

Neither fixture changes the response, its license label, or the text produced by the original decoder. The raw HTTP response bytes and the original provider's normalized JSON payload are retained separately. The latter is the actual document/transfer representation; it is not labeled raw wire JSON.

The Hebrew bytes differ, including qamats characters and the order of combining signs. The test compares UTF-8 bytes and fixed digests, rather than relying on Swift's normalization-aware string equality.

The original three-field edition identity (family, language, title) comes from the original registration after strict response validation. Returned sources have no profileID, generationID, startLine or endLine; those fields remain absent. No source range, local corpus profile, generation or independent second provider is invented.

## Original capture path

LiveSefariaComparisonCaptureTests.swift is an evidence-only capture driver. It is not installed in the repository's default test target. It invokes unchanged original components:

1. SefariaTextProvider, its client, strict exact-edition implementation and URLSessionTorahTransport.
2. PinkhaSefariaRegistration.make from the actual admitted PinkhaSharedTorah source.
3. TorahProviderRegistry.read from original pinned Core fc4b0aca347e6ad9f9172231b3f06d0fba184fea.
4. TorahSourceTransfer(segment:document:) after the registry attaches the returned source.

The recorder delegates requests unchanged to the original ephemeral URLSession transport. It permits only the two known exact reads, with no search, fallback or retry, and records URL/status/body bytes. Four original transport calls returned HTTP 200: metadata and selected text for each edition. Default cache behavior is unchanged; these are transport-response receipts, not a packet trace.

The earlier search receipt grounds the exact request parameters. They become accepted result identities only after original provider/registration/registry response validation.

The separate module's registration is a tracked symlink:

- Admitted path: Modules/PinkhaSharedTorah/Sources/PinkhaSharedTorah/PinkhaSefariaRegistration.swift, Git blob 4c450dab5393b5068445fe289b6cfc2036e61d5e.
- Target: ../../../PinkhaKit/Sources/PinkhaSharedTorah/PinkhaSefariaRegistration.swift.
- Resolved original source: Git blob 9fb255fb7b68dd0cb553d1cbe7eef7418a88e4c0; SHA-256 70f2a5685fa22ee7dd9400c68b53134b7442ded7cd1735ea13a33c145fc903fe.

The unchanged resolved source is compiled into the focused test module to invoke its existing internal registration. This does not claim a full PinkhaSharedTorah package or App build. provider-source-inputs.json, original-registration-symlink.json and native manifests identify every input.

All 14 original Core files match the previously retained pinned native manifest byte for byte; original-core-reuse.json records that reuse. No provider, Core, decoder or storage replacement was created.

## New offline Research acceptance

The existing class gains one method: testRealSefariaEditionFixturesPreserveCaptureAcrossReopenAndComparison.

It loads the actual fixtures through Bundle.module and verifies:

- Fixed returned titles, license labels and text hashes; distinct real editions and Hebrew bytes.
- Actual document, transfer and source agreement; full original payload retention; absent optional identity fields.
- Language, actual language, family and license against the retained provider payload.
- Rejection when excerpt-retention permission is false.
- Two collected editions, idempotent repeated capture, and one unchanged canonical relation for the verse.
- Serialization of the existing metadata fixture store and reopening through a fresh original Research repository.
- Exact reopened excerpt/payload bytes, source context, version title, license and direction.
- Exact basket, header and segment comparison selections.
- Insertion transfer preservation, including text, payload, license, timestamp and source context.
- Rejection of a document from the other edition.
- No unintended metadata or canonical relation changes while reading.

The existing ResearchTestStore and ResearchTestAssociations are reused. This is component persistence acceptance, not physical native storage, Object.Show or cold application reopen. No new persistence implementation is introduced.

The unchanged real Package.swift processes Authoring/Fixtures. actual-package-fixture-admission.json records its exact blob and both added file hashes. Native fixture bytes equal the committed real-package resources.

## Native results and retained failures

Explicit toolchain: /Applications/Xcode_27.2.app/Contents/Developer; Xcode 27.2 build 27B52; Apple Swift 6.4.2 (swiftlang-6.4.2.1.9, clang 2100.4.1.1). The existing private component workspace/cache was reused. This is not a claim about the machine's default Xcode.

| Gate | UTC | Result |
| --- | --- | --- |
| Capture attempt 1 | 05:32:09–05:32:14 | Compile failure before HTTP: link text staged as Swift. Retained. |
| Corrected original capture | 05:33:46–05:33:50 | One method, two exact-edition reads, four HTTP-200 transport responses, zero failures; enumerated inputs stable. |
| Research attempt 1 | 05:35:52–05:35:54 | Compile failure before tests: original schema/T5 definitions missing from the focused closure. Retained. |
| Research attempt 2 | 05:37:55–05:38:00 | Further original schema definition missing; compile failure before tests retained. |
| Complete original Research closure | 05:39:56–05:40:02 | One new method, zero failures; unchanged test and fixtures; enumerated inputs stable. |

Only unchanged original source files were added to resolve these admission errors. No assertion or product source was weakened or modified. The successful provider capture was not repeated.

Successful capture log SHA-256: 464964a71dffd5fb751dda057437d0712439e8619496fd713c791f2d729241a7.

Successful Research log SHA-256: a401a2a2c76d40d0a5912da6a5ea491b554eb69ac1ef13bf6a394ed676f262a3.

All receipts, logs, before/after manifests and package readback are retained under native-capture/ and native-research/. The initial Python import error is recorded in operational-admission-errors.json; it caused no staging, test or HTTP request.

## Reused evidence and remaining gates

reused-search-readback.json preserves the older original search evidence: two hits but only one actually opened edition. Its Ta'amei text SHA matches the new text. It does not establish the Miqra open or a replayable two-edition transfer. The older Maktabah-provider run is not relabeled as current Anytype-provider acceptance.

The focused native runs did not replay accepted R14/R18 controls, provider search/continuation, export tests or other old methods. The existing automatic full workflow subsequently ran its full gate as recorded below. No manual full CI or App build was dispatched.

Broader IDEA09 remains open: physical two-pane interaction, scrolling, Hebrew/RTL layout, device acceptance, original native storage and full App gates remain with their owners. This is not T7 completion or acceptance of the legacy expanded-source path. Original PDFKit copy failure and older-toolchain PDF structure failure remain unchanged.

Publication is branch-only; root owns shared intake and release. Automatic CI is observed separately without a premature green claim.

## Automatic CI79 observation after publication

The unchanged automatic workflow ran on commit 4a84312ad46df0b55bfd0de13cf8dae085cca523 (run 47276622002, job 144851822074), using Xcode 26.4.1 / Swift 6.3.1. The actual full PinkhaKit package compiled and loaded both real package fixtures. The new Research method passed in 0.024 seconds; the entire Research class passed 17/17. XCTest executed 90 methods with two unexpected failures, both original PDFExport.swift:37 exportFailed guards. A separate Swift Testing helper subsequently exited with signal 10; no complete Swift Testing count is inferred.

The existing vector export method passed and its upload step succeeded, reporting artifact 15813118176 (6344 bytes). This lane did not independently download that archive. Full CI79 remains FAILURE. No native selective test, network capture, or manual workflow was repeated. Full decoded job log SHA-256: bea257b18bcb4d3fb38b48dd9462fb2950317c3a3d53c1a67519fe3e94f39030. Raw response metadata, minimal excerpts and exact assessment are retained in ci-79/.
