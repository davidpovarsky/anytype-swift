# FINAL03 Torah domain and T5 consumer evidence

Source commits: `f44b0b39c16310abe1e7be900dd4400baff60550` (canonical Any note identity) and `7fee9ca5c6af94068a0faf8c252f68a16dccf21d` (Space-wide Notes).
The root publisher mapped the first commit to public `00590d0f22f08e2f0ff567f938c68d5c6f80d20c` with the same tree. Later public mappings are recorded by the integrating owner.

## Product changes

- Preserve original durable Any note-plan JSON/fingerprints and phase IDs; new plans persist the existing TorahNoteSourceIdentity metadata, including exact edition identity.
- Resolve Notes through the same native T5 related-document query as In Documents, followed by fresh original document/block association reads. No second index, storage service, creation journal, editor or Inspector was introduced.
- Keep existing local-origin note IDs. Additional rows retain native Space/object/block identity. Both Heart and Any adapters expose noteTarget for exact native navigation; the protocol/default/open callback is the Inspector consumer's separate change.
- Preserve source quotes, note bodies, unrelated sources and later links during guarded unlink retries. A legacy pending plan cannot adopt a concurrently replaced exact-edition source.
- Requery before opening or admitting unlink; reject wrong-Space candidates, malformed identity, cancellation and denied access. Coverage and availability remain those of the original T5 query.

## Executed qualification

Mac2, Xcode 27.2, Swift 6.4.2; exact original TorahInspectorCore `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.
Complete original Core/PinkhaKit/PinkhaAnyEngine/PinkhaAnyIntegration source modules were compiled in a bounded component harness. Crypto is original `e8d6eba1fef23ae5b359c46b03f7d94be2f41fed`; the harness used its existing local ASN1 `917b472dbe53ba699cbb0495f9a95a084bc6364d` dependency checkout, not the release owner's mutable cache.

28 component tests passed (20 Any notes + 8 Space projection), zero failures, exit 0 at 2026-12-03 22:10:43 UTC. Native host object/journal authority is represented by explicit dependency fixtures in these component tests; this does not certify the native SDK or the mounted application. The original eight Any tests were preserved. All 141 tested/parsed source inputs were byte-compared to commit 7fee9ca5 and original Kit fc4.

The first 968 Core attempt failed because its original selection contract lacks the current exact-source members. A later incremental attempt exposed zero-mtime staging reuse; refreshing modification times rebuilt the changed module without changing source bytes or assertions. All failure and success receipts are retained.

- Mac receipts: `/Users/m1/builds/pinkha-final03-domain-20261203/stage1`
- Google receipts: `/mnt/development/projects/evidence/pinkha-final03-domain-20261203/domain-native-component-receipts.tar.gz`
- Receipt archive SHA256: `0c5f342d18718c46d7cac44340af35d32c97400937abc2221c511be7af90a076`
- Successful log SHA256: `8ed544fda85a6044c5950ac796c2721b9841a1b09700e5d513caf09a142c0a7b`
- Source manifest SHA256: `2c84bad5f5a4c5f98df456cc08578c84b89e37df0d132ef0d2c55abfaea3a4f0`
- Source-equivalence receipt: `/mnt/development/projects/evidence/pinkha-final03-domain-20261203/source-equivalence.json`

## Gates retained

Native SDK/full-index ACL/freshness six-query-three-mutation acceptance, mounted iOS/UIKit/UI2/R08, offline cross-client/app acceptance, physical-device acceptance and release integration remain NOT_RUN by this worker. Historical valid evidence is retained; cancelled run 46469673728 is not PASS. No SDK producer, native49d capability pin or protected upstream code was changed.

## Properties source reopening follow-up

Product commit `1f8d11575801deaf069de257d7ff118968d217b3` fixes a separate native consumer defect: Properties and its source picker discarded recorded exact identity when reopening an association. The existing identity now exposes its generation-independent persistent source; the original Core selection initializer restores book, edition, profile and range. Present or future malformed metadata and changed provider/reference are rejected through the original UI error handlers, with no legacy fallback. Ordinary legacy section/segment and Hebrew/English behavior is retained.

Seven new domain cases executed on Mac2 against the original Core fc4 and complete current PinkhaKit sources, with zero failures/exit 0. The two original presentation callers and all five changed Swift files parse successfully; parse is not full presentation-module typechecking or mounted UI acceptance. The earlier 28 tests were not rerun. These seven tests cover native payload JSON round-trip, exact quotes, retargeting, corrupt/future metadata, bilingual legacy selection, explicit unversioned identity and non-source refusal.

- Source packet: `/mnt/development/projects/evidence/pinkha-final03-domain-20261203/properties-reopen-source.tar.gz`, 91,509 bytes, SHA256 `824716ec0f8b0f87a2bd9ca627280adb5db6814875cf60903657a70246bc95ab`.
- Source manifest: 69 files, SHA256 `9b239d31efb5e048253fd48d05d87bf77b248c43679e1ffccd920df02988fc50`.
- Raw receipt packet: `properties-reopen-receipts.tar.gz` beside the source packet, 1,908 bytes, SHA256 `f8220a6dc74aebde19b0177dbadb5b5514ddfec9b5af549c8a7aa92c43b193c4`.
- Successful log SHA256: `41f09b8a96853c952eb8e1e9729bb8a6af2c348cce4eda0b765bbc0aa82300e0`.
- The actual source graph starts at merged consumer cohort `70b1a222dfa04fab8acf6b851d427e805c3bdc0d`, which includes the root's `6c87de7f2d9f7ff1a22cd51f15b4bfa9a2a36461`.

The original NotesSyncKit sink remains owned by PRO-01/PRO-02. Current Fix3 lacks the raw source ID required by the native source-v1 contract; a ledger hash, filename or replacement UUID is not a substitute. No duplicate importer, source binding or production capability activation was introduced.

## SDK 0.1.6 consumer intake and tagged native note carriers

The original SDK intake changed the association read contract. Its native repository intentionally rejects the legacy canonical-array projection when a document contains structural quote effects. The Notes consumer still used that legacy projection, so an otherwise valid canonical note in such a document failed with `unsupportedSourceProjection`.

Before changing this path, the original 20 Any note component cases were re-executed against the actual SDK 0.1.6 source cohort at `bcbe6eba8efe0834cfbc1a1a999bdb8fdf8a8893`. They passed with zero failures and exit 0 at 2026-12-03 22:39:06 UTC. This run was required by changed Engine/Integration source inputs; it does not extend the earlier projection or native application acceptance.

- Current-cohort raw receipts: `/mnt/development/projects/evidence/pinkha-final03-domain-20261203/cohort-current-receipts.tar.gz`, 22,236 bytes, SHA256 `14ec1618900f13b5c8575f07389378b6d1054054cf4ec979e3a44a639a2d460e`.
- Actual test log SHA256: `fa5dd12b812244e6843915eb2ce6d6415bc64ab6a8fe600f25b4d6dc231efc71`.
- Source manifest SHA256: `5fb82e7f7e9ad04beddd013813b292089ddd5f5082f5b400dc85128c187c66fd`.
- Current-cohort source archive: `cohort-current-source.tar.gz`, 240,284 bytes, SHA256 `7334e6d2b96e212cc4c12a1e972c80656bc96278c61853ef7dbabb11fe75c596`.

Product commit `9ea3d81234f5c9cd967edd06404e0f8faf938f68` changes only the Any Notes consumer, its presentation adapter and focused tests. It reads the original repository's tagged `associationListing` for candidates admitted by the same original T5 query. Each invocation reads current associations; its per-invocation reuse does not create a persistent cache or index.

The new Any-specific `AnyTorahSpaceNoteReference` retains the complete native listing and the matched structural quote effects. A carrier is never flattened into a canonical association or assigned a canonical mutation identity. Actual canonical associations continue through the original projection. Known Pinkha quote sources require the original effect to remain reachable and the exact target block to be present in the native read. Their original payload has no stable book/edition/profile identity, so they remain explicitly unversioned. Opaque original provider sources are refused rather than guessed or silently reported as an empty result.

Documents with structural quote effects remain read-only for the existing canonical unlink operation, including when the matching note itself is canonical. Both the new wrapper and the service enforce this restriction before an append. The original canonical unlink overload remains available for existing consumers. When the repository provides tagged reads, the native UI adapter uses the complete original T5 Space result, which includes the originating document, instead of first calling the now-unsupported legacy origin-array API. The older repository path and existing local-origin behavior remain unchanged.

### Actual red and green component results

The new regression `originalTaggedListingKeepsCanonicalNoteReadableAndReadOnly` was first run against the pre-fix service. Compilation succeeded and that one test failed with the actual `unsupportedSourceProjection` error. The failure log is retained, SHA256 `c07ca2d4d5eb01f8d7a90ec5643f378bd8bf2a50282abac2dff41076c6da4ecd`.

After the fix, 27 tests passed in two suites, zero failures, exit 0 at 2026-12-03 23:00:11 UTC: the 20 existing Any note cases plus seven new tagged-listing orchestration controls. These controls exercise canonical coexistence, exact quote block and carrier retention, inactive/reachability refusal, opaque source refusal, fresh removal, current-Space checks, denied permission and cancellation. The new test assertions were not weakened to obtain the passing result.

The seven controls construct explicit DTO/protocol inputs using the original quote-capture contract, codec and native-read parser. Their dependency actors do not prove signed native exports, actual operation-closure authority, live ACL state, native search completeness or a mounted application. In particular, a fixture field describing a verified operation closure is only parser input; it is not evidence that a native verifier ran.

- Raw red/green receipt archive: `/mnt/development/projects/evidence/pinkha-final03-domain-20261203/tagged-notes-receipts.tar.gz`, 18,955 bytes, 15 members.
- Receipt SHA256: `903ff3489066143b9553829cd35ddfb88cf325094aa0a1457efcdb02bfdab3ce`.
- Successful log SHA256: `8ce33392ffa7412029cf41c5682fa3cfa7624de3b3452bdf316b9665cc535950`.
- Delta source archive: `tagged-notes-source-r1.tar.gz`, 14,881 bytes, SHA256 `4c22fedbb87ce6fb760e6b7aa570a4a36f8a64265e3e23d14ee42e3483be8fb9`.
- Exact source-equivalence receipt: `tagged-source-equivalence.json` beside the raw archive. All 148 tested/parsed inputs match immutable product commit `9ea3d812` and original Core `fc4b0aca`.
- The same isolated Mac2 toolchain, original Crypto and local ASN1 pins documented above were used. The release cohort uses a different ASN1 pin; this small component graph is not a receipt for that full graph.
- The native presentation bridge parses successfully. Full PinkhaAnyUI typechecking and UIKit application execution are outside this receipt.

### Original native-vector gate is still unavailable

The new `AnyTorahNativeNoteListingTests` suite also contains a genuine corpus-dependent test using the unmodified original `NativeTorahVectorCorpus` loader and its `collisionRead` export. It compiled but was not executed. No constructed DTO was substituted for that suite.

The original owner's `/mnt/development/projects/evidence/unified-documents-pro-20261201/PRO02-STATUS.json`, updated at 2026-12-03 22:20:07 UTC, records under `torahAtomicNativeFixtureReview`:

- `publicVectorCorpusAvailable=false`, `gateAccepted=false`.
- `R2_ACTUAL_FAIL_TWO_SUBCASES_SEVEN_METHOD_PASSES`: two failed subcases, seven method passes and twelve selected methods.
- `02-sdk-reader-and-public-vectors` and `03-any-store-and-allocator` remain unexecuted.

The separate native HTTP boundary pass does not provide these vectors. A successor export was requested from the existing owner in UD-G3 task `1221057425238990`, comment `1221151169882266`. The required original manifest/source/gate hashes remain mandatory. This worker created no native fixture producer or substitute export.

The genuine vector test, native T5 index coverage, installed corpus, cross-app offline/edit/delete propagation, native ACL revocation, mounted note navigation, per-row read-only UI and physical-device gates remain NOT_RUN by this worker. Existing source and component evidence must not be reported as product acceptance.

## Selection reentry and sibling integration review

Commit `ef8950cbbfc9de71d114b35b350bd56c3a15492f` adds only a regression in the existing `AnyNativeTextRendererTests.swift` fixture. It suspends a captured read while actual mounted document selection changes range A to B to A, and while focus changes away and back. Unchanged selection must remain valid, but restored equality must not revive invalidated authority. The original controlled HTTP fixture remains explicit. Syntax passed; execution requires the UIKit/native runner and is NOT_RUN here.

The production range/focus invalidation correction belongs to the Hanlin consumer owner. Read-only review also identified two concrete original Inspector integration issues: cleanup after catalog retention could be skipped by an invalidator-install error, and a saved exact association could open before the shared provider registry had been prepared. The Inspector owner accepted the cleanup correction and the existing-service preparation route. The latter cold-open seam was confirmed in both native Any and the Heart host. These sibling changes require their own commit and execution receipts; they are not included in the 27-test claim.
