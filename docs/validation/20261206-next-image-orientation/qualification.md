# Native image orientation and original DOCX display preservation

Conversation: `conv-255b921ab603498188a57fe1ea49dfdb`
Agent: `agent-ebb7b5e133444fe2b05edab1e3730b6d`
Asana: [image orientation follow-up](https://app.asana.com/0/1219604672449660/1221197897770903)
Branch: `codex/chatgpt-wave15-next-image-orientation-20261206`

## Implemented result

The original Core/PDF/UIKit capture consumers now represent PNG/JPEG orientation with the named ImageIO orientation contract, independently of UIKit raw enum values. Encoded dimensions, display dimensions, native identity, filename and provider bytes remain distinct. PDF draws the original decoded raster through the original CGContext transform. It does not re-encode image media.

DOCX preserves the original `word/media/imageN.ext` byte for byte. A non-upright image additionally receives a separately labelled lossless `imageN-display.png` from original Apple ImageIO/CGContext. The main DrawingML blip points at the upright display representation; standard Office 2010 `imgProps/imgLayer` preserves a relationship to the original bitmap. The extension has no invented editing effect. Original metadata identifies both media parts and the native derivation. Upright and text-only output retain the original complete output signature.

The new display path retains the source RGB/gray color space, ICC bytes, 8/16-bit depth and alpha. Actual ImageIO encoder readback checks dimensions, orientation, profile/depth and every relevant rendered color/alpha component. It excludes only row padding and the explicitly unused fourth component of opaque RGB. There is no 8-bit, gamut, resampling or corrupt-input fallback. Unsupported native pixel tuples fail explicitly.

Production orientation commit: `2a84ac1e54772657427c0355b1d91131df2f3f4b`.
Production DOCX preservation commit: `6cd428d08762d1ff0c4ec8769a70a408c4fd46f0`.
Qualified source: `1acf6ac51d3b8532e7b0d6745d92cb3f4e206b91`. The final child only renames a conflicting fixture local; it changes no production byte or assertion.

## Actual qualification

On the authorized Mac1, explicit Xcode 27.0 (27A266a), Swift 6.4, original full PinkhaKit and pinned TorahInspectorKit `fc4b0aca347e6ad9f9172231b3f06d0fba184fea` were used. The native component compiled the unchanged original `PinkhaNativeDocumentExporter.swift`, SHA-256 `1fccffb1bcbd7f7667868656168903b846591317b68174616ebbaf026f63b9b8`, and the actual app ZIPFoundation pin `02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0`. No FileService/provider/SDK substitute was introduced.

R9 ended at 07:07:28 UTC on 6 December 2026: **10 methods passed, zero failures**, with all 284 captured inputs unchanged and both dependencies clean at their exact revisions. It checked all sixteen original PNG/JPEG orientations through the actual adapter and all ZIP entries/CRC/whole-part equality; original-media bytes and canonical metadata/relationships; independent ImageIO orientation-oracle comparison for every decoded color/alpha component; Display P3 with partial alpha; genuine sixteen-bit RGB low bits; gray eight/sixteen-bit profile and dimensions; original corruption assertions; original full upright/no-image controls; and the original table/footnote/pagination interaction.

R10 ended at 07:09:03 UTC: **all sixteen actual product DOCX documents passed installed Apple QuickLook**. The original RGB bounds remain PNG ±3 and JPEG ±12; original corner-order/aspect checks are unchanged. A new physical-size check also compares each output against its actual upright counterpart within two raster pixels. Upright images measured 137×69; quarter-turns measured 69×138 against the expected 69×137. The previous 35×69 half-scale defect is absent. The original sixteen documents and all other reader inputs remained unchanged.

The actual upright and quarter-turn PNG thumbnails were also viewed. Both contain the original before/after text and the image at the measured position and orientation; no icon or unsupported-file placeholder was accepted. This is a first-page QuickLook observation, not Microsoft Word or complete multipage acceptance.

## Measured large document and cancellation

The real native case contains 512 original paragraphs and three original 2048×1536 image blocks. It produced all sixteen expected parts and all original paragraph runs in **953,990,375 ns**. The native test-process lifetime peak rose from 81,215,488 to **232,603,648 bytes**. That peak includes fixture construction and earlier work in the same test process; it is not an isolated allocation measurement.

A separate actual export task signalled invocation start. Cancellation was requested after that signal and one millisecond. The task returned `CancellationError` after **30,666 ns** and returned no parts. This proves the recorded invocation-boundary cancellation case. It does not claim that ImageIO itself was interrupted.

## Retained red and diagnostic phases

| Phase | Actual outcome and interpretation |
| --- | --- |
| R1 | New fixture did not compile without conditional FoundationXML import; zero tests. |
| R2 | Upright baseline: one method passed, one failed with fourteen unsupported-orientation assertions. |
| R3 | Four methods passed; corner method failed with 304 numeric color assertions. The fixture painted Generic RGB while declaring sRGB. All failures remain retained. |
| R4 | Only corner fixture input colors changed to explicit sRGB. All numeric bounds remained unchanged. The one method's 32 modern/legacy PDF cases passed. |
| R5 | Actual adapter ZIP2 passed for all sixteen outputs and original corruption. This did not establish reader behavior. |
| R6 | Actual installed QuickLook: six passed, ten failed. EXIF plus DrawingML transforms produced wrong orientation and half-sized quarter-turns. All raw DOCX/thumbnails remain preserved. |
| R7 operations | Source staging and first identity admission each recorded NO_DISPATCH under the then-current disk/RAM guard. Neither started a compiler. |
| R7b | One finite Tools-only identity-transform ZIP diagnostic passed, preserving the sixteen raw images and every other original part. |
| R7c | The unchanged original R6 verifier passed all sixteen diagnostic identity-transform documents in QuickLook. This disproved the earlier hypothesis that this reader ignored EXIF mirrors; that hypothesis was withdrawn. |
| R8 | New preservation fixture failed compilation because a file-extension local and XML-extension local shared the name `ext`; zero tests. Raw warm-cache products are explicitly distinguished from a newly executed bundle. |
| R9 | Fixture-only name correction; product and assertions unchanged. Ten original/new methods passed. |
| R10 | Sixteen actual product DOCX documents passed native QuickLook orientation, original RGB bounds, aspect and physical size. |

The R7 diagnostic is not the production design. The independently qualified production representation avoids relying on each reader's EXIF policy while retaining original encoded media. No rejected phase has been rewritten or relabelled as a pass.

## Exact receipts

The companion `orientation-phase-ledger.json` gives every phase directory and sealed manifest hash. R9 carries 1,141 source bindings, 780 distinct source objects and 48 native products (28,996,988 bytes); R10 carries 42 bindings, 21 source objects and 17 reader products.

- R9 native log: `a4a03ca66869bedfe8083e00371cbe67117a1159b9782b594dbc4fe729aa1ac8`.
- R9 result: `653a2781c6b1e4b5d5051c35b2eea1b6b870c9700f731fef719a607d5b942910`.
- R9 native product manifest: `9e42a73fbf2f6ba59f37d2dbc3e384fa8d986fc870974089c4d3446d465a0d76`.
- R10 result: `1adcc42f3ec31ae6ec8b27aabf61e08af39e1b500d5f5e943cc93c31a64a21a8`.
- R10 verification: `f2657ae998ac326f643a972bba6a0dafc50d6219e27017b2febdba936912fce9`.
- R10 reader product manifest: `fe943d69ef6195c5d8690494d9c7fd218f6e500737ce7fa270ec9f9549042f53`.
- Exact original complete upright/no-image signature: `75a059602e1182b3afe8ee3222b0540a41188e199d23840e0718e2732bf7fbbc`.

All owned compiler/test/reader process IDs and process groups were observed closed; native leases were finished. No foreign tree, source, cache, process, device or lease was changed. Native admission used fresh installed-header-bound libproc counts, actual kernel/RLIMIT limits, memory pressure, live storage declarations and explicit peer forecasts.

## Remaining gates and next work

Original UIKit capture eleven methods are still **NOT_RUN**. The next distinct work is to inspect their whole original dependency closure against the newly qualified original f34 SDK and thirteen original frameworks; no extracted protocol/FileService/DTO substitute is allowed.

Microsoft Word rendering and editing round-trip are untested. QuickLook thumbnails do not qualify full multipage/footnote presentation. CMYK, float and other unsupported native display tuples remain explicit refusals. The existing strict PDF RGB63/69, mixed eighty-paragraph logical-copy and long-paragraph default CoreText work-limit gates remain open.

The original provider, SDK producer, snapshot/read envelope, cancellation ownership and author provenance are retained.

## Primary contracts

- [Microsoft MS-ODRAWXML 1.3.3, original and processed bitmap data](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/7e1f1524-1569-4aa2-a6c9-aab2d855bd48)
- [Microsoft CT_PictureLayer](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/b56e43bc-1ce2-4463-a335-895bcd622102)
- [Microsoft CT_PictureEffect](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/2b64c69f-53f9-4ffb-8efb-94acbde44df5)

The independent native ImageIO reference is `CGImageSourceCreateThumbnailAtIndex` with `kCGImageSourceCreateThumbnailWithTransform=true` and a maximum dimension equal to the original maximum dimension; no downscaling is requested.
