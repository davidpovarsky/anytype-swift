# Depth-safe native footnote traversal

## Product change

The original footnote projection recursively copied its complete ancestry set at every descendant. The traversal now keeps one active-path set and an explicit depth-first stack. A deep native note no longer consumes a Swift call frame per block or retains a copy of every ancestor prefix.

The same original projection still rejects cycles before consulting prior ownership, rejects conflicting explicit note anchors or ownership, accepts shared descendants of the same note, and retains document-array order. Original identifiers, source text, references, note numbering and exporter layout are unchanged.

## Native comparison

The original complete PinkhaKit package was bound to development merge `bc8057e592cfe3b933c3173d0993ee6749b791f5`, with the same new five-method fixture in both phases. The only product delta is `Authoring/Footnotes/PinkhaFootnotes.swift`.

- Product before SHA-256: `270c9340bae2408b5dbb06e6898344c8af46e8fb6818e6f632131cf8d3dfd618`.
- Product after SHA-256: `783dae5e83906c6beedba591afc943689832a4446510118f1a779a48dd6d767e`.
- Fixture SHA-256: `c9e3d37b905cb8d7cc028e1a2533c127b0a4f8dfa72c028b3cf121be0360f1bf`.
- Original `TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea` remained clean and unchanged.
- Baseline: 2026-12-14 16:58:22–16:58:48 UTC, five methods passed.
- Candidate: 17:00:37–17:01:00 UTC, nineteen methods passed, zero failures.
- Closure: 17:02:36 UTC, owned process group and compiler/test source references absent; all 365 source hashes unchanged.

The new fixture covers valid notes with 256, 1,024 and 2,048 descendants, complete DOCX note/body ownership, a shared descendant with reversed native array order, duplicate edges, a repeated explicit root, cycles, conflicting note ownership and conflicting explicit anchors. The candidate also runs the five exact-ID regressions and nine unchanged original export/projection regressions, including cancellation, native PDF indentation, restrictions, Undo and 1,100-block ordering.

All ten complete DOCX-part SHA-256 values match between baseline and candidate. They are retained in `comparison.json`; original Hebrew, niqqud, English and emoji text is unchanged. This is part-level export equivalence, not a claim about Word or mounted application acceptance.

## Bounded timing observations

Each figure is the median of three projection-only measurements, in milliseconds, on the new Mac1. The semantic assertions do not use timing thresholds.

| Native note depth | Original | Candidate |
| --- | ---: | ---: |
| 256 | 1.388 | 1.262 |
| 1,024 | 7.170 | 4.952 |
| 2,048 | 18.550 | 9.991 |

At the largest measured depth this projection took approximately 46% less time. These observations concern the isolated projection, and do not describe whole-export speed, maximum supported depth or application performance. The original baseline was functionally correct for these inputs; no crash or correctness failure is claimed.

## Evidence and staged intake

Baseline log SHA-256: `47c1d5a38c1aac27f75191caaaaad9d07e8fa75fa7727396c4fc612b83c364b2`.

Candidate log SHA-256: `88e0ed8f0ac513091a367cd08bbdfc24f7e1b58689f3bd5f82d855a7c0b51b6e`.

Verified packet: `deep-footnote-native-20261214.tar.gz`, 47,955 bytes, SHA-256 `8471e59c5669cad864af4054ae42990e695e8e9e6b2559a6310445b829e4eddd`, retained on Mac1 and under `/mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/` on GCP. It includes raw logs, manifests, original baseline source and comparison/closure receipts.

The preceding exact-child-identity fix also passed all thirteen tests after merge on `bc8057e`, 16:56:36–16:56:38 UTC. Its separate post-merge packet is `export-identity-postmerge-20261214.tar.gz` (23,100 bytes, SHA-256 `e788ac1cf87cea924eacd8311620e5f765f5d84ef335b08f0ac9ed8a219be29d`).

This increment follows `0b6260dc` on the existing Yael export branch for Shira's development integration. A fresh merged-source check follows integration. Broad PDF colors/copy, full App, physical device and release gates stay separate.
