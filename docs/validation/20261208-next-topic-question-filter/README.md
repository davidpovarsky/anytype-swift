# Local filters for the original topic questions review

## Product behavior

The existing linked-question review now offers its own query, question kind, inclusion of resolved questions, and an exact saved-capture choice. It shows the visible count against the full linked-question count, distinguishes an accepted empty read from no filter matches, and provides a clear action. New or retired reviews reset the local filters. The explanatory text explicitly says the board's filters are not copied into this review.

Query, kind and open-only matching delegate to the existing `PinkhaResearchBoardProjection`. Search covers question and resolution text with the original whitespace/AND/case/diacritic behavior. The capture choice uses the saved UUID, with original ordinal/provider/edition labels; repeated references and editions remain separate choices. An unknown capture UUID matches nothing.

Filtering returns the original `Row` values. It never rebuilds a restricted input, deletes other matches from a displayed row, changes coverage, upgrades incomplete links, or creates a new canonical index. The existing batch preparation, complete group/question/record witnesses, presentation-generation guard, fresh authorized read and final original question route remain intact. A change in a hidden question, an unselected capture, an unrelated canonical record or its exact date bits can still retire a retained action.

## Exact scope and provenance

Task: 1221287165818597 under IDEA06 1219881052322677, implementing the original linked-question consumer.
Owner: agent-30674a23edc04dc3b3771c6d255c64dd / chat-b7578f4c020e43849da5337f9fd906ab.

Parent: `307f06876910888a4344d0ae22dd5b76ae204c85`.
This includes batching product `bcf707b073a3fbd2500bf352ce129e45f02f4f4a` and its exact independent source peer. The original SourceQuestions body and existing fixtures are untouched. The feature is not rebased onto the older shared branch that lacks batching.

Only TopicQuestions Core, its original View, a new real PinkhaKit fixture, and these docs are changed. No WorkspaceModel/View, provider, SDK, metadata store, QuestionReview, formatter or canonical producer is edited.

Positive original ownership is the live IDEA06 story1221202793844308 plus its matching Git claim02392eae and current batching task1221278824255810. The exact three-host read completed once as job_e46c1c3a7b9f; all2,212 observed command groups and original GCP transports/controller closed. No dirty exact scope or unknown row with materialized scope was found. Missing/broken/bare roots and bounded-discovery gaps remain held. This does not release other owners.

## Source verification and acceptance boundary

The complete one Core insertion and seven View operations replay forward and backward to the actual parent bytes. The original Core input/batched construction/action/state and the complete View read/navigation/retirement suffix are byte-exact. The full coverage/source-label/scope-label body remains byte-exact. All retained contract and fixture Git blobs are checked.

The new fixture contains ten methods in the real PinkhaKit XCTest target. The original TopicQuestions fixture contains ten methods; these twenty form the immediate component suite. The source packet also retains seven SourceQuestions methods and ten batching methods, for thirty-seven methods across those four exact files. This count is scoped to those files and does not count every test elsewhere in the package.

Native tests, Swift/App typecheck and grammar, mounted UI, VoiceOver, RTL/iPad/device behavior and performance measurement have **not run** for this feature. No timing or speedup claim is made. The finite64-capture/128-question fixture checks semantic preservation only. The original failure histories and acceptance requirements remain open.

## Information classification

These source/docs and hash references are safe to publish. Complete ownership stdout, foreign registration/lease bodies and private current-authority packets remain on GCP; no encoded copy is included. The whole-source inverse contains only original public Swift and the new fixture. See `ownership-scope.json` for exact private-original hash references.
