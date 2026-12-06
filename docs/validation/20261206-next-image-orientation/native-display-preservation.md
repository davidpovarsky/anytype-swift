# Native image orientation: original media and display preservation

Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Agent: agent-ebb7b5e133444fe2b05edab1e3730b6d
Asana: 1221197897770903
Branch: codex/chatgpt-wave15-next-image-orientation-20261206

## Observed native outcomes

| Phase | Frozen source | Actual result |
| --- | --- | --- |
| R1 | 42ada631ea2651821c78db5fad32ac3c741b64df | Compiler failure, zero tests. FoundationXML import was conditionalized in the successor. |
| R2 | bf6004b537ac996d39741e27bee5f1d347860a5f | Two methods: one pass, one failure with 14 valid non-upright input refusals. Complete upright/no-image controls retained. |
| R3 | 2a84ac1e54772657427c0355b1d91131df2f3f4b | Five methods: four pass, corner method fails 304 RGB assertions. Exact failed inputs retained. Generic RGB fixture paints were inconsistent with the declared sRGB numerical expectation, including upright controls. |
| R4 | 2dbacfe51bf197c1084e02349b8b9d07401fa3ee | Only corrected corner method: all 32 native PDF cases pass. Explicit sRGB paints changed only that method's input; PNG bound 3 and JPEG bound 12 are unchanged. No replay claim for R3's four methods. App grammar two files passed; original App eleven methods remain NOT_RUN. |
| R5 | 4108d783caa5d32884b6f837871e2866b8bf1a2e | Two methods pass: sixteen genuine DOCX archives through the byte-identical original NativeDocumentExporter, and original corruption refusal. Every member, CRC and original media byte survives. This did not establish visual correctness. |
| R6 | 40dfd5fcf71e0226c6875bdfceffb359b1e1b16e | Installed Apple QuickLook actually renders sixteen thumbnails: six pass, ten fail. PNG and JPEG orientations 1, 2, 4 pass; 3, 5, 6, 7, 8 fail. All original twenty inputs unchanged, own PID/groups closed. |
| R7 preparation | 3ca1b89fe8aa0ce51b1be22356fba38073da1700 | First Mac1 source admission refused at 06:36 UTC because declared foreign storage growth plus OS margin did not fit. No source checkout/native child. A later measured capacity event permitted staging at 06:47:41; controller job_0a2a1958868b submitted. Outcome was pending when this document was frozen. |

R6 produced a byte-identical thumbnail for orientation 3 and orientation 1. Quarter-turn colored areas were approximately 35 by 69 pixels, versus the upright 137 by 69 pixels: the requested physical size was not retained. Orientations 5/7 and 6/8 also collapsed to matching thumbnails. These are retained observations. Double application of intrinsic EXIF and DrawingML is a hypothesis, not an accepted cross-reader explanation.

R6 immutable local phase: /Users/m1/builds/pinkha-next-image-orientation-255b921a/native-docx-reader-r6.
Its source maps contain 42 bindings and 21 unique CAS objects; seventeen retained native executable/thumbnail products total 805,929 bytes.

- Product manifest: d630ccac6b4756802d8128f42a03e7c6fca556652cda95859eaf761c6ec31afb
- Original result: 24a9cc0cea2cff76deb2f7b475b7ea30fd450082e0676a04e5f16135eb45e654
- Full measured reader observations: 6c5dee80c95a2da04850c18ca9d1ab16822ecf167f5bac5284544a74dc8fb38f

## Explicitly authorized preservation successor

Root reviewed the existing four-file consumer allocation and approved this successor after the actual R6 failure. Product source 6cd428d08762d1ff0c4ec8769a70a408c4fd46f0 changes only the original PinkhaDOCXExport.swift. Core, UIKit capture and PDF drawing remain byte-identical to the accepted orientation increment.

| Item | Original representation | Additional display representation for non-up images |
| --- | --- | --- |
| Encoded media | word/media/imageN.png or imageN.jpg, exact provider-returned bytes | word/media/imageN-display.png, explicitly derived by native CGContext/ImageIO |
| Image relationship | Original imageN relationship and source metadata retained | imageNDisplay relationship used by the visible main blip |
| Original association | Existing block and native file identities retained | Standard imgProps/imgLayer points to original imageN; no invented effect or new native identity |
| Orientation | Original encoded dimensions and EXIF orientation retained | Display dimensions, upright orientation and identity DrawingML transform |
| Provenance | Existing dataProvenance remains native-provider-returned | Separate displayMediaPart, displayMimeType, displayOrientation and displayDerivation fields |
| Upright/no-image | Existing serialized paths unchanged | No derivative or new metadata introduced |

The native renderer uses the decoded original color space and component depth, integer pixel transforms, no interpolation and no color-space fallback. It checks PNG's actual decoded dimensions, orientation, profile/ICC and component depth. It compares every actual color/alpha byte against the original-profile CGContext output; row padding and an explicitly unused opaque RGB component are not source content.

Unsupported native pixel combinations fail explicitly. That refusal does not constitute full support for every PNG/JPEG pixel format. In particular, source-level construction does not prove that every installed native RGB/gray 8/16-bit tuple is supported. There is no silent 8-bit conversion, gamut reduction, reencoding of the original, replacement provider or external codec.

## Frozen qualification source

687cfca1a65b148e5dbc946ebc03f5b975ca2c9e adds the successor fixtures and reader size assertion. At this document's freeze, all new native methods are NOT_RUN.

The original ZIP adapter and exact original ZIPFoundation pin remain unchanged. The new gates retain every original raw-media/CRC/corruption assertion and add:

- Independent full-resolution original ImageIO orientation oracle and complete decoded color/alpha comparison.
- Native P3 partial-alpha cases for all eight orientations.
- A genuine sixteen-bit fixture with strict low-bit reflection equality; no eight-bit fallback expectation.
- Native gray eight/sixteen-bit profile/depth cases.
- Original complete upright/no-image controls, original table/footnote relationships and full native ZIP parts.
- Three full 2,048 by 1,536 images with 512 original paragraphs, native test-process peak/time measurements, and cancellation after export-task invocation begins. This boundary does not claim interruption inside an ImageIO call.
- All existing QuickLook RGB/corner/aspect expectations plus a physical-size check against the actual upright thumbnail, retaining the 2-pixel size bound.

The separately frozen raw-media identity diagnostic changes only one DrawingML transform in each copied original package, using original ZIPFoundation and preserving every other member byte and CRC. It can distinguish the installed reader's EXIF behavior; it cannot establish a product workaround or Word compatibility.

## Primary contracts

- [MS-ODRAWXML 1.3.3 Pictures](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/7e1f1524-1569-4aa2-a6c9-aab2d855bd48): processed visible bitmaps can retain the original picture and editing data; applications normally display the processed view without reapplying editing data.
- [ImageProperties](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.office2010.drawing.imageproperties): standard imgProps extension URI and original imgLayer relationship.
- [CT_PictureLayer](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/b56e43bc-1ce2-4463-a335-895bcd622102): original picture relationship; effect sequence is optional.
- [CT_PictureEffect](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-odrawxml/2b64c69f-53f9-4ffb-8efb-94acbde44df5): artistic/color effects do not define a rotation effect. None is fabricated.
- [Wordprocessing extent](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.drawing.wordprocessing.extent): final drawing dimensions.
- [Apple native ImageIO orientation transform](https://developer.apple.com/documentation/imageio/kcgimagesourcecreatethumbnailwithtransform): independent native orientation reference.
- [Apple native image destinations](https://developer.apple.com/documentation/imageio/cgimagedestination): original native PNG encoder used for the explicitly labelled derivative.

## Gates that stay open

R6 visual failure remains a failure. No DOCX visual success is inferred from XML or ZIP. Word and edit round-trip acceptance, full multipage/footnote reader presentation, original UIKit/App/device gates, exact PDF text color, mixed Hebrew logical-copy and original CoreText effort/cancellation constraints stay separate and open. No original failed receipt or assertion is deleted.
