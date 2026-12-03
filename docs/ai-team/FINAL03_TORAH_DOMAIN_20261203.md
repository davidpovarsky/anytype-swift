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
