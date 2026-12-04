# IDEA04: verified Hebrew daf and range formatting

This leaf completes a concrete missing display behavior in the existing shared formatter. A retained, verified Sefaria reference such as `ברכות ט״ו ב-ט״ז א` now displays as `ברכות ט״ו ע״ב-ט״ז ע״א`. Canonical identifiers, raw provider labels/payloads and custom display overrides are unchanged.

## Scope and source

- Isolated branch: `pinkha/completion-export-20261204`, base `440c5d5664e9cb03827e5496dc0c34c815a12e52`.
- Asana leaf: https://app.asana.com/0/0/1221170580635743, under IDEA04 https://app.asana.com/0/0/1219855647918183. Root journal: https://app.asana.com/0/0/1221170360846664.
- Ownership was checked in current Asana, Heartbeat, exact Git worktrees and live processes before each source extension. FINAL04 explicitly handed off the source/evidence with no active runner; its source worktrees were checked, rather than inferring availability from report age.
- Changed implementation: `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/TorahAssociationDisplayFormatter.swift`, SHA256 `3ed0139f08f1318861b19dcee44fe00c82087ed93862213f467390f1ab9606dd`.
- Core regression file SHA256: `6777ac2026e5d879f814ca4252e4b96b825eb4477b4fe8312eb28e97ca69da8d`.
- Existing native export test extension SHA256: `844b74997066a308ed1373b87ee157ae4141db85dec0afd793c35c17318ed3c9`.
- Original app export adapter is byte unchanged, SHA256 `1fccffb1bcbd7f7667868656168903b846591317b68174616ebbaf026f63b9b8`. Original PDF renderer remains SHA256 `e6eab80a2e40cf3b92dd4fe7e6f5aed7a91792f467160b83d1b4a0bc70ec10ff`.

The implementation formats a reference only when provider ID/kind, exact canonical and Hebrew bytes, address types, indexes and the original reference suffix agree. It copies the Hebrew title from the verified label. Unknown or inconsistent metadata falls back unchanged. It supports same-section line ranges and cross-daf ranges; a provider-normalized whole daf stays exactly as supplied. No Hebrew title is inferred from English, and no document or source data is rewritten.

Five exact public resolver responses are checked into the existing test fixtures: Berakhot 15b–16a, Berakhot 15a–15b (normalized by Sefaria to the whole daf 15), Berakhot 15b:1–3, Genesis 1:15–16, and Mishneh Torah Prayer 1:6. Their URLs, HTTP 200 receipts and SHA256 values are in `public-resolver-receipts`. No private text was sent.

## Actual verification and retained failures

All commands ran on Mac2 with Xcode 27.2 in the private directory `/Users/m1/builds/pinkha-completion-export-f3d749a0/formatter-acceptance`. The harness uses seven original production export/model sources hash-matched to the pinned base, the unchanged original app adapter, original TorahInspectorCore `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`, and original ZIPFoundation `02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0`. It has its own cache. `final-inputs.json` identifies all 56 actual inputs. It does not substitute SDK models or implementations.

| Receipt | Exact observation |
| --- | --- |
| `baseline-receipt.json` | Three new tests on the original formatter: five expected assertions failed; the mismatch/override control passed. |
| `after-r1-receipt.json` | Initial implementation: five focused methods passed. This is an intermediate source, retained as such. |
| `after-final-receipt.json` | Final source: four methods passed; the expanded fixture table failed to find a new resource in the stale nested XCTest resource bundle. |
| `resource-admission-final.json` and `after-resource-receipt.json` | All seven actual current resources were byte-verified. The generated native bundle accessor's supported `PACKAGE_RESOURCE_BUNDLE_PATH` pointed to the current product bundle. Only the affected table was rerun, without rebuild or assertion changes: one method passed, covering five public fixtures × three locales × three styles = 45 combinations. |
| `native-export-r1-receipt.json` | One new existing-adapter case passed: actual DOCX archive and actual selectable PDF, one genuine footnote, formatted citation, exact canonical attribution and niqqud. The accepted R7 native case was preserved and not rerun. |

The final acceptance is **six distinct focused methods across the stated receipts**, not a claimed combined suite. The original five missing-marker assertions from the baseline and the resource-loading failure remain in the archive. All original 30 assertions in `testPDFContinuesActualFootnoteParagraphsAcrossPages` are byte unchanged.

## Actual output files

- DOCX: `f0e21c74d80a94067fb887d14216283979253e2cf195a0b50eb5ef31394425ac`.
- PDF: `0d5e70cddbce4b3e21c878182ee1a49bb952a38f4c9f3585e7501e24596ecbb0`.

Both files are in the evidence archive under `formatter-acceptance/native-artifacts-r1`. The actual one-page PDF was rendered at 144 DPI and inspected: Hebrew direction, pointed word, superscript reference and real bottom-page note are readable with no clipping. This is a public component fixture, not a document opened from native storage.

## PDFKit mixed-number copy remains open

The original R16 continuation-copy failure remains **FAIL**. Its historical DOCX, 110-paragraph PDF, structural fixtures, source-identity and syntax receipts are reused rather than repeated.

New tiny native diagnostics show that physical continuation is not required: a single CoreText line contains an exact left-to-right run `The original footnote text continues. note-end-12`, with increasing glyph positions, but PDFKit extracts its suffix as `12-The original … note-end`. Direction attributes, run/line ActualText, native frame drawing, PDF/A and native grouping do not resolve it. The AppKit experiment retains the Latin marker but reverses Hebrew, so it was rejected. No experimental renderer, altered text, hidden text layer or assertion weakening was committed.

The localized all-Hebrew citation accepted by the new native case **does not fix or replace that mixed-number acceptance gate**. Original app typecheck, editor/save/reopen/Undo, device/multi-client acceptance and TestFlight release remain outside this component result.

## Evidence custody

`pinkha-completion-export-evidence-20261204.tar.gz`: 465253 bytes, 109 members, SHA256 `9a36079c6bd2c43a70fad6fa6aae294907155360ca181a02b83cd490bcb3c5ca`. It includes native logs, receipts, exact diagnostic sources/outputs, failed and passing controls, the final input manifest and real DOCX/PDF files. Every member is listed in its `MANIFEST.json`; transfer/readback verifies the archive and every member. Source reuse review records why the retained seven-source export closure was selected and excludes five later unrelated provider changes from that old harness.

The shared source provenance map is reserved to the root integration owner, who will update the existing formatter fingerprint when merging this leaf. This branch does not change another owner's source map, native engine, editor, permissions or storage.

Direct copies for review: [DOCX](artifacts/pinkha-formatted-reference.docx), [PDF](artifacts/pinkha-formatted-reference.pdf), [native PNG](artifacts/pinkha-formatted-reference.png). PNG SHA256: 37ff13a0899b3e617e31b88a88d5c03be6b04f356fde0f1ff990629ec14d872b. The PNG/render receipt were added after the immutable109-member archive; the source DOCX/PDF copies are byte-identical to that archive.

The deliverable PNG is a native CoreGraphics rendering of the unchanged PDF on its normal opaque white page canvas at144DPI (1191×1684). The first sips preview had a transparent canvas and was rejected after visual inspection; that exact control is retained as artifacts/rejected-transparent-preview.png, SHA256 e6a84280e5aa4a2b1c1b83e74e9a2ffa78d8298a03aee6434eaddfe4d32eb7b9. The renderer source and receipt are included; no PDF content was changed.


## Original-package resource correction

Root integration review found that the original PinkhaKit manifest omitted the five new Authoring/Fixtures JSON files. The successor adds only that resource declaration and preserves all pins, test assertions and fixture bytes. Actual original-package SwiftPM discovery now admits all five, while both original PDF fixtures remain under the already admitted Torah/Fixtures directory. Four manifest/discovery commands exited0; the retained wrapper inventory failure and saved-output-only correction are documented in [resource-registration/README.md](resource-registration/README.md). This is resource admission evidence, not a new product test run or a resolution of the original PDFKit failure.
