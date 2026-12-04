# IDEA02: preserve distinct reference candidates

This scoped change repairs the original Linker response decoder and candidate model. Swift String equality treated canonically equivalent but byte-distinct returned references as the same option. The original native baseline lost alternatives, cleared ambiguity, aliased candidate UI state, and could attach a different reference's Hebrew display metadata.

## Source and scope

- Base: `5402503c9806d27212597aca3fde628b77be2f5c`.
- Branch: `codex/pinkha-completion-reference-candidates-20261204`.
- Scoped Asana child: [1221158352155911](https://app.asana.com/0/1219604672449660/1221158352155911).
- IDEA02 parent `1219878105398561` and root journal `1221170360846664` stay open.
- Original service blob: `0c2054ec17f6fd4f4b5dc9a81196d6b4b5599abe`.
- Corrected service blob: `e1d712f8c34c72cb1350e3889d7924429ff1783e`.
- Existing test file final blob: `08f0e0c79d2d12bcfcb5c6f5db93e2eaa7e27fd2`.

Only the original `PinkhaReferenceRecognition.swift`, its existing test file and this evidence directory change. Fresh explicit original-owner handoff, Asana, canonical Heartbeat, actual linked source hashes and process checks are retained in `ownership.json`. The source map contains no entry referencing this service; the map and shared refs remain unchanged.

The original native View uses candidate.id for ForEach and its linked-state Set. The original AssociationBridge uses candidate.canonicalReference as providerValue. The correction keeps the canonical field byte-for-byte and gives only the opaque UI ID a lossless ASCII encoding of its UTF-8 bytes. Reference deduplication and display metadata lookup use Data keys. Sorting preserves the previous order for non-equivalent strings and adds a UTF-8 tie break for equivalent strings. Consent, cancellation, HTTP, offsets, citation validation and provider resolution remain in their original flow.

The [official Sefaria Linker API](https://developers.sefaria.org/docs/linker-api), read on 2026-12-04, describes multiple refs as ambiguous alternatives and indexes refData by returned reference. The new controls use constructed contract-valid responses. They are not represented as references observed in a live provider response. No new Linker POST or private-text upload was performed.

## Original red and same-test green

| Gate | Original source | Corrected source |
| --- | --- | --- |
| Start UTC | 2026-12-04 07:35:38.395172 | 2026-12-04 07:42:59.184118 |
| Finish UTC | 2026-12-04 07:35:48.848581 | 2026-12-04 07:43:07.534648 |
| Selected XCTest methods | 3 | Same 3 |
| Result | 24 assertion failures; exit 1 | 0 failures; exit 0 |
| Input hashes unchanged during run | Yes, all 126 | Yes, all 126 |

The three methods cover:

1. Composed/decomposed Latin and Hebrew canonical-equivalent references, both returned orders, and an exact duplicate: distinct byte identities retain two alternatives, ambiguity, deterministic order, exact citation and original UTF-16 range.
2. Stable repeated candidate IDs, independent IDs for distinct reference bytes and selection ranges, and independent Hashable/linked-state behavior.
3. Exact Hebrew-label matching, a canonical-equivalent mismatched key, and literal raw JSON containing both distinct metadata keys through the original Foundation parser.

The original Foundation NSDictionary retained both keys in the failing baseline. The defect was the later Swift String-keyed conversion, so no replacement parser was added. The exact same test bytes are used before and after the fix. The original eleven accepted methods and helpers are byte-identical and were not selected. The original live public response fixture was admitted unchanged only because the existing test class must compile; its previously accepted live-fixture method was not rerun.

Raw log SHA-256 values:

- Red: `cc9fba28776f01e21c3a3c5ff3c39fbe6407d8826d066f712635718f1cfa8ebb`.
- Green: `d944c4b8e80a6c6fa31cd693a74f5489f632094613c737f136038e78b30027fc`.

Input manifest SHA-256 values:

- Red: `6f861547bcf67183c57994a1f05f241a618b98f5d344a25a8c3047f64933ffa6`.
- Green: `f5218b4a3ea4ecfc6399b52b97c96756bc2f0e787cf2e4562ece162d9d6ec3b8`.

## Native admission and limits

Both actual runs use Xcode 27.2 build 27B52, Apple Swift 6.4.2, and jobs 2 on Mac2. Commands, literal toolchain paths, receipt times, launch/process records, per-input Git blobs and SHA-256 values are retained under `native/`; the admitted Package.swift and runners are under `native-component/`.

Our own completed quote component graph/cache was reused sequentially. It admits original PinkhaKit 78, Loc 4, Presentation 5, TorahInspectorCore 14 and TorahInspectorUI 20 source files, three test/fixture inputs, package and runner. The unrelated Presentation Session/test files remain explicitly pinned to already published quote commit `a9df769b163118a22deec39f83abcde7220866df`; their tests were unselected. All relevant original Recognition/Kit inputs are bound to base 5402503 or the exact scoped source/test delta. The original product package manifest and SDK pin `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` are unchanged.

Independent peer source review is retained in `source-review.txt`. It is a source-only review, not an additional native run. Final idle readback at 07:45:21 UTC confirms no owned process and all 126 final input hashes unchanged.

This is focused original service/model acceptance. It does not claim mounted UIKit, full IDEA02, native Heart persistence, whole-app regression, new live provider traffic or release acceptance. Shared integration remains a separate owner gate; source maps, producer/pins, root PDF work and shared refs were not changed. No duplicate accepted suite or manual CI dispatch was started.
