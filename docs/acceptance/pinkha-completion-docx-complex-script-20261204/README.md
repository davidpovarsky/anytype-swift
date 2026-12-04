# Preserve Hebrew code formatting in native DOCX export

The original DOCX writer declared Courier New for Latin code but left Hebrew code using the inherited complex-script font and size. This change adds exactly three OOXML formatting attributes in the original writer: the inline code complex-script font, and the Code paragraph complex-script font and size. It preserves the original adapter, source text, footnote structure, bidi behavior, and surrounding paragraph formatting.

## Source and ownership

- Base: `5402503c9806d27212597aca3fde628b77be2f5c`.
- Branch: `codex/pinkha-completion-docx-complex-script-20261204`.
- Scoped Asana child: [1221159548699902](https://app.asana.com/0/1219604672449660/1221159548699902).
- Stage3 parent `1219882515725832` and root journal `1221170360846664` remain open.
- DOCX source: original `89d9669ac765e4a29963d8f28a7b8359a4508097` → corrected `c4eab5b496cb02b9982c55d2349edff092f15584`.
- Existing native exporter test file: `040db46574fb1395fd213df87a0ab0e24945f799`.
- Original native exporter adapter remains `15df34dcd8e7d5fd2a8a499502fd365a9e7bb525`.

Fresh Asana/Heartbeat/actual linked Git source/process checks are retained in `ownership.json`. The prior DOCX XML preservation task is explicitly completed and integrated. Actual original FINAL04 core/longdocs and our prior source/test files were tracked-clean; sparse files absent from the filesystem are excluded from clean-source evidence. Mac original files were inspected read-only, with no exporter job active. Root PDF code, its canonical export tests and handed-off cache, original UI/SDK producers, maps and shared refs are excluded.

## Concrete user path and OOXML contract

The existing native snapshot maps a real native code paragraph to `.code` and an inline keyboard/code mark to `.code`. The original DOCX run emits `w:rtl` for Hebrew. Microsoft’s OpenXML documentation explains that RTL run formatting uses the complex-script font and size slots, and a missing complex-script size inherits from an earlier style level:

- [RightToLeftText](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.righttolefttext?view=openxml-3.0.1)
- [RunFonts](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.runfonts?view=openxml-3.0.1)
- [FontSizeComplexScript](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.fontsizecomplexscript?view=openxml-3.0.1)

The original Code paragraph specified Courier New and 21 half-points only in the non-complex slots. Its inherited defaults explicitly specified Arial and 24 half-points for complex-script text. Inline code likewise omitted the complex-script font. The correction adds `w:cs="Courier New"` to both code declarations and `w:szCs w:val="21"` to Code paragraph style. Inline code retains its surrounding paragraph’s size. Existing bold/italic complex-script pairs and other styles remain unchanged.

The tests resolve the actual exported archive’s declared style inheritance using Foundation XML parsing. This verifies OOXML formatting semantics. It is not a claim that Microsoft Word was launched or that a particular installed font rendered visually.

## Original native red and unchanged-test green

| Gate | Original source | Corrected source |
| --- | --- | --- |
| Start UTC | 2026-12-04 08:07:58.612480 | 2026-12-04 08:09:21.884136 |
| Finish UTC | 2026-12-04 08:08:11.031541 | 2026-12-04 08:09:26.416036 |
| Selected XCTest methods | 2 | Same 2 |
| Result | 5 assertion failures, exit 1 | 0 failures, exit 0 |
| Inputs unchanged during execution | All 151 | All 151 |

The first method exports a Hebrew/niqqud code paragraph, a separate Latin code paragraph, and ordinary Hebrew text. It verifies the effective font and size in the actual DOCX, including unchanged Latin and ordinary-text controls. The second exports inline Hebrew code with bold/italic formatting plus a real footnote with a code paragraph. It verifies the inline inherited size, ordinary text, original complex-script bold/italic/RTL flags, real footnote reference/body, and exact UTF-8 text.

The same original adapter and pinned ZIPFoundation package produce and unzip both archives in both runs. The exact test bytes are unchanged between red and green. The original three native export methods/helpers, prior R7/XML/formatter/PDF acceptance, and unrelated quote/Reference methods are unchanged and unselected. No duplicate accepted suite was rerun.

Raw log SHA-256:

- Red: `5fbae7f9c6870c32f8ed64bdd6a7c3946c54abaf01213e54f9b05dc962960004`.
- Green: `6564a7df293e71415af7084badbc923d758179b629d11ac9d3548993b71ccd27`.

Input manifest SHA-256:

- Red: `a7a59f7766d1e1d1b3f684b76c31946047c0927eebf91777415061c010de2d7d`.
- Green: `a8add72f2154bf72aafd94757ec5020aa815040e59816b5a649b2259253d5883`.

## Actual artifacts and preservation

| Artifact | Phase | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| code-paragraphs.docx | Baseline | 9,156 | `65171ed3fd13e2bcc1561577b19007960f23e988d833290e7a0426064427662c` |
| code-paragraphs.docx | Final | 9,195 | `37cf087dfd3e45b45f578a13641b39616a5a0561ca6ec16f9a8f22367ac52c21` |
| inline-code-footnote.docx | Baseline | 9,582 | `2db5269375f5748ac2851ec57456ad7f5c7cce9a7a366247f47f2a04aaec57b6` |
| inline-code-footnote.docx | Final | 9,640 | `3d876525a3654033c636ea0aaf29b2561163db3cfbdc79ff2a2b790ee62a4331` |

All four archives retain successful ZIP CRC and XML parsing. The paragraph artifact changes only `word/styles.xml`. The inline/footnote artifact changes only `word/document.xml` and `word/styles.xml`. Removing precisely the three intended new attributes from changed XML reproduces the baseline XML bytes. Every other decompressed part is byte-identical, including the genuine footnote body and native document provenance. Raw artifacts are retained in `artifacts/baseline/` and `artifacts/final/`; `artifact-readback.json` records the comparisons.

## Execution provenance and remaining gates

Both actual runs use Xcode 27.2 build 27B52 and Apple Swift 6.4.2, jobs 2, in our own sequential component workspace/cache. Literal commands, toolchain paths, 151 input hashes, launch records and receipts are retained under `native/`; the admitted package and runners are under `native-component/`.

The original 23 ZIPFoundation input files were copied read-only from the completed original coreqa source directory after matching the immutable previously accepted DOCX manifest, SHA-256 `b26f46e6f57d5f1e9d8413053e03637861fd62c80ba3238a39feb127ca61c544`. They retain the actual original App pin `02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0` (0.9.19). SDK pin `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` and original adapter remain unchanged. This reuse accesses source files only; it does not borrow another owner’s build cache.

The existing component graph also retains already-published quote a9df and Reference4e875 source/test inputs, explicitly pinned in the manifests; their tests are unselected. Only DOCX source differs between native red and green. The final idle readback at 08:12:16 UTC confirms all 151 final input hashes and no owned process.

Independent source/spec and final raw archive/native-receipt reviews are retained separately. Both are CLEAR within their stated scope; neither added a native run or visual Word acceptance. A read-only preflight initially found rg unavailable on Mac; its corrected filesystem inventory succeeded before any native mutation or test. The raw native baseline itself compiled successfully and is retained intact.

Shared source intake, full App/SDK/device acceptance, mixed-direction segmentation, visual Word rendering and release remain separate gates. No PDF repair, TestFlight success or full Stage3 completion is claimed. No manual CI dispatch was started.
