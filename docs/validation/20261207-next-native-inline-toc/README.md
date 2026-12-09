# Original inline table of contents: refresh and paragraph-edit repair

Status: **source implemented and published; Swift compilation and original App execution have not run**.

Task: [1221263943046499](https://app.asana.com/0/1219604672449660/1221263943046499), under the existing live-TOC requirement 1220172423938123. Implementation owner: agent-8af61d3d52e94198b2d2a0e250635bbb / chat-f4487ab8e6b34c8dabbdda5d676e76ed, conversation conv-255b921ab603498188a57fe1ea49dfdb.

## Product change

The original in-document table of contents subscribes to flattened block IDs and individual block resets. Flattened IDs are deduplicated. A complete document refresh can keep those IDs while promoting a paragraph, demoting a heading, or changing a heading's level. The reset publisher emits only individual block events, so it does not cover that complete refresh. Existing per-heading subscriptions update their title, not TOC membership or hierarchy.

The provider also rebuilt every heading item and subscription for every individual paragraph edit. The repair adds the original document's general-refresh subscription and filters the original block-reset stream. A reset remains relevant when its ID already has a heading subscription or its current original InfoContainer entry uses H1, H2, H3, or H4. This covers promotion, demotion, deletion, and level changes while allowing unrelated paragraph edits to leave the TOC objects and subscriptions intact.

Ordinary block events already handled heading changes before this repair. That behavior is preserved; it is not presented as a newly discovered missing path.

Exactly one production file changes:

- Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/TableOfContents/TableOfContentsContentProvider.swift

The existing hierarchy builder, title subscription, localization/placeholder behavior, renderer, layout, ViewModel and tap-by-block-ID callback remain original. Four original function bodies are byte-for-byte unchanged: init, updateContent, buildTableOfContents, and setupSubsriptionFor. The changed event-wiring function and one small predicate are documented by the complete source inverse and the minimal diff.

## Source lineage and narrow upstream exception

The qualified starting point is 83eac610282470663ef9ae493070ee4576f07d49. Its 2,926-byte provider has Git blob dd98f156108845ac782e0b0f9a9dbaf5afb600fb and SHA-256 b1e72d814d9a666cdb955070b83fba45f83ee2ac635f308af095b42e69ece503. It is identical to the whole original provider at anyproto/anytype-swift develop 7f4faf14b1d14274564a182c223d408527ce028f.

The file remains classified UPSTREAM_OWNED. The user's current instruction explicitly requests development of the original editor, live TOC and long-document behavior, isolated publication, and truthful Asana/heartbeat updates. Root's exact current source allocation is retained verbatim in root-source-allocation-r1.json, SHA-256 9123c7e0635d3da4379e182b6b85d3e78a5852b135bad03a9bd74e8ce4436526. The original final class owns these private subscriptions, so the repair belongs in that original class. This record covers only this precise event-wiring correction; it does not authorize broad upstream changes.

Existing Sidebar, Workspace, BaseDocument event producers, shared SDK, CSQLite, Heart and App build owners retain their scopes. The global upstream exception register is unchanged.

The normal linear source history is:

| Role | Commit | Exact source change |
| --- | --- | --- |
| Qualified original | 83eac610282470663ef9ae493070ee4576f07d49 | Existing product |
| Same-fixture baseline | 5e46e7b9d243d5a91b282bbbadcb3f379a04feaa | Add only the 14-case AnytypeTests fixture; original provider remains exact |
| Candidate | d4b33cde06f576468acc6274f926888af21102a0 | Change only the original provider; fixture remains exact |

The candidate provider is 3,761 bytes, SHA-256 d41919fd795e130c8713a03fadfaa43f1dc9811ce1e0f646b9954771db52bcee, Git blob 1e2821f531749b0cee2214414b9afecabf3a2be5.

Rollback is a normal follow-up commit restoring that one provider from baseline 5e46e7b9, while retaining the fixture and this evidence. No force push or shared-branch edit is part of the delivery.

## Original App regression fixture

AnytypeTests/TableOfContentsContentProviderTests.swift is identical in baseline and candidate: 20,268 bytes, SHA-256 307ad34b0403189fd5ed4972cdf209742d41139543a592c94b11cb854eeb7653, Git blob de349618fb016cc4e078967017e880855a168ce8.

The fixture constructs the actual original provider, uses the real Services InfoContainer and BlockInformation/BlockText factories, and consumes the real children, block-info, reset and receiveOnMain extensions. A narrow test event source implements the existing document protocol and publishes explicit snapshots and original update payloads. Its two publisher contracts follow the pinned BaseDocument implementation; it does not replace the production document or validate the upstream event producer.

The suite is serialized on the main actor. The original receiveOnMain uses DispatchQueue.main asynchronous delivery. Two explicit continuation-based queue turns cover the provider update and the initial heading-value deliveries created by rebuilding. No sleeps, fake scheduler or timing threshold substitute for actual Combine delivery.

| Test | Observable requirement |
| --- | --- |
| initialHeadingHierarchyAndIDs | Original four styles, Hebrew titles, document order and original nesting |
| generalRefreshPromotesSameIDParagraph | A same-ID complete refresh adds a newly promoted heading |
| generalRefreshDemotesSameIDHeading | A same-ID complete refresh removes a demoted heading and updates following depth |
| generalRefreshRelevelsFollowingHeadings | A same-ID level change recomputes all following original levels |
| generalRefreshRemovesLastHeading | Demoting the final heading restores the original localized empty state |
| blockStyleChangesRemainObservable | Existing individual-block promotion, relevel and demotion remain effective |
| childIDChangesRemainObservable | Original flattened-ID insertion, deletion and reordering remain effective |
| paragraphEditPreservesHeadingIdentity | An unrelated paragraph edit preserves item references and actual subscriptions, with no TOC replacement publication |
| mixedBlockBatchRetainsHeadingChanges | A mixed batch still processes its heading change |
| headingTextBlockUpdateRemainsObservable | Original heading-text block updates still publish the current title |
| unhandledTitleKeepsOriginalHeadingItem | Original per-heading delivery updates exact Hebrew/niqqud/emoji text without replacing the item or rebuilding children |
| longDocumentParagraphBurstPreservesSubscriptions | A document with 2,048 paragraphs and 64 headings retains all heading references and subscriptions across 64 paragraph edits |
| firstGeneralRefreshLoadsAnEmptyDocument | The first original general refresh populates an initially unopened document |
| providerReleaseCancelsAllSubscriptions | Releasing the provider removes its weak reference and balances actual document/heading subscription cancellation |

Source analysis predicts that the four same-ID general-refresh cases and the two paragraph-identity cases distinguish the unchanged provider from the candidate. **These are expected discriminators, not recorded baseline failures or candidate passes.** All 14 cases must run on both exact source points using the same fixture.

The exact qualified project.pbxproj is unchanged and matches original Git blob 88772019f5aa881432cc6b1bea1fc4bb2a63c108 / SHA-256 16ea0510d7e29e5b35cb603e668d76697ae084ad0579e54828fc86a9d5ccdad6. Its original synchronized AnytypeTests group includes ordinary new Swift test files and does not exclude this fixture. That is source membership evidence, not a compiled-target claim.

## Verification and remaining acceptance

The Python source checker verifies the complete provider inverse, all four unchanged original function bodies, identical fixture bytes and 14 distinct test methods. It does not compile or execute Swift and has no App, renderer or Native acceptance role.

The first static checker mistakenly included the fixture protocol's open/update/close methods in its test-method count. It failed before producing its source report. The complete original checker and failure remain in source-checker-r1.py and source-checker-original-diagnostic-r1.json. Version 2 restricts enumeration to the actual test-suite body, passes the original 14-case count, and leaves both product source and fixture unchanged. The source checks were not weakened.

| Gate | Recorded state |
| --- | --- |
| Exact source and isolated scope | Implemented; whole baseline/candidate bodies read back |
| Provider source inverse and original-body preservation | Verified by complete static source check |
| Identical 14-case original App fixture | Written and source-verified |
| Swift parse/typecheck and original App build | NOT_RUN |
| Exact original App baseline/candidate fixture | NOT_RUN |
| Real editor navigation, rendering and iPhone/iPad acceptance | NOT_RUN |
| Measured latency or memory improvement | NOT_MEASURED |
| Deployment/TestFlight | NOT_RUN |

The genuine target uses the original Anytype.app test host; its existing iOS deployment is 27.0 and it has no Catalyst or Mac-designed-for-iPhone substitute. Original App consumer/build and SDK/CSQLite handoffs remain required. The source allocation provides 160 MiB disk / 256 MiB RAM and zero Native/compiler/cache/simulator or Mac source-staging allocation. No alternative test host, standalone renderer or new App wrapper is supplied.

Before implementation, Root revalidated current Asana ownership, qualified Git, upstream source, heartbeat and the retained three-host read-only observation. Every observed provider HEAD/index/physical body was original and clean. Bounded discovery truncation and unknown/unobserved owners remain protected; no stale record was treated as a release. Reader and transport closures were recorded before any later independent Mac custody activity.

The task remains open for original-host and device acceptance. Source identities, exact source allocation, the original failure, the final source proof and public-body readback are delivered together.
