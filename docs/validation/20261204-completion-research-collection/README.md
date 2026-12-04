# Research collection: validate before canonical association mutation

The original `collect` path now refuses unsupported owned metadata before creating a canonical association. Duplicate captures still return the existing capture without a write. This is a narrow successor to the already published metadata preservation guard; its earlier six cases and 17 original methods remain unchanged and were not rerun.

- Parent commit: `2e29f5024c682840fc31ea58849d650d8e684366`, tree `788198cc3b94e28bd59bea4d58cabdd3f2279095`.
- Branch: `codex/pinkha-completion-research-collection-20261204`.
- Scoped task: [1221156971914380](https://app.asana.com/1/1219597879016953/task/1221156971914380).
- Product: `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchRepository.swift`.
- Tests: `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchRepositoryTests.swift`.

## Demonstrated failure and correction

The root's independent intake review identified an ordering defect: `collect` can call the original association repository's `upsertAssociation` before the new private `save` guard rejects unsupported metadata. A rejected collection could therefore leave a canonical relation that is absent from the basket.

The new native regression started from the published 2e29 product. It saved a real basket row through the existing repository and protocol fixtures, added an unknown field at the envelope or owned-row level, then tried collecting a distinct canonical source. Both cases returned the expected metadata error and attempted no metadata CAS, but each still performed another upsert and left the new Genesis 1:2 relation. This is recorded as an actual failure.

The correction adds one existing validation call, with one explanatory comment, immediately after the duplicate no-write return and before any canonical mutation. The private save guard remains in place for other mutations. No association implementation, metadata adapter, wire format, public API, source identity or retention policy changed.

| Native invocation | Result | Meaning |
| --- | --- | --- |
| Baseline `job_5c6c312252d4`, 06:38:08–06:38:14 UTC | Actual exit 1; two methods, four failures | Two unknown-shape cases each upserted and left a relation; compatibility control passed |
| Fixed `job_232d9339e06a`, 06:39:41–06:39:45 UTC | Actual exit 0; two methods, zero failures | Two refusal cases and one directly affected compatibility scenario passed |

`testResearchCollectionRefusesUnknownMetadataBeforeAssociationMutation` verifies unchanged upsert count, canonical relations, metadata CAS count and exact stored UTF-8 bytes, plus a fresh component reopen. It has two cases: unknown envelope and unknown owned-row data.

`testResearchCollectionKeepsNormalWritesAndUnknownDuplicateNoWrite` verifies ordinary empty and nonempty collection, reopen order, and duplicate collection against metadata containing both kinds of unknown field. The duplicate returns the original capture ID without upsert or CAS and leaves all metadata bytes unchanged.

Sentinel's baseline wrapper exited successfully after retaining the actual failed native result. It does not turn that failure into a PASS.

## Exact original package and native evidence

The full original PinkhaKit package, manifest, resources and lock were used with the existing private `spm-build-bookmark` cache on Mac2. All 165 source/resource inputs and all 417 original fc4 dependency files remained stable across each invocation. The dependency manifest is referenced from a97e4c94 in `dependency-reference.json`, not duplicated.

The changed product actually recompiled at green log lines 66, 68 and 70. The test binary changed from UUID `91022407-18D2-33AB-B51A-5BF223D2AFE3` to `C813E3E5-95D0-3C31-B2F5-DF906738EFE4`. The native receipts bind source, compiler invocation, dependency, binary and actual exit status.

| Artifact | SHA-256 |
| --- | --- |
| Fixed product | `09bd76d2f29e8738f79b2707be6676e6dc7dcf6cd5012e413b10bbbbf26b28d6` |
| Test file | `34c16f502bcea6950e0c7ef1b19ee1779e2b297944b2fad4439d1e4a2bc90027` |
| Red raw log | `215be32510c16b8dd40a33195b05ac2f8d206664d8364cb7f544fb85c57e0e6e` |
| Green raw log | `81aab9a863479c45040389fb517911c208fc7ee456dac3d2e36653635c2f44ce` |
| Native archive, 29610 bytes | `8f3292a701265fca435e740f87c20f2ef5599c9eb389902e56bf63c517299d1e` |

Native evidence: `/Users/m1/builds/pinkha-completion-engine-f3d749a0/research-collection-evidence/`.
Retained archive: `/mnt/development/projects/evidence/pinkha-completion-research-collection-20261204/native-evidence.tar.gz`.

## Ownership and limits

Fresh 06:34 UTC Asana, Heartbeat, actual peer source Git status and process checks are retained. Original FINAL02 Mac and FINAL04 core Research targets were present and clean. Longdocs lacks the files and was not treated as an owner receipt. The prior published branch and evidence remain immutable.

Removing the two product lines restores the whole 2e29 product byte-for-byte. Removing the two added methods and two fixture counter lines restores its entire 19-method test file. The earlier six accepted preservation cases and real two-edition fixture remain exact and unselected.

Nested `TorahSourceTransfer` / `TorahSourceReference` belong to the original frozen Core codec; `PinkhaSemanticTextAnchor` belongs to the original shared editor codec. This leaf does not redefine their schemas or claim preservation of arbitrary future nested members. `rawProviderPayload` remains an opaque string. The guard's accepted scope is the existing metadata envelope and rows owned by this repository.

This is original native component validation with the existing protocol fixtures. It does not establish cross-store atomicity on a subsequent CAS conflict, real Object.Show/ACL/owner lifetime, App cold reopen, cross-client acceptance or TestFlight readiness. Wider IDEA01/03 and native producer gates remain open. No SDK, Journal, UI/editor, writer, workflow or provenance-map change is included.
