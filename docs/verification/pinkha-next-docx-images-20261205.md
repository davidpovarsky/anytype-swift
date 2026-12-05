# Native image payload and DOCX image export — 2026-12-05

Parent: PINKHA-NEXT-COMPLETION-PRO / conv-255b921ab603498188a57fe1ea49dfdb.
Asana journal: 1221195729950908. Image task: 1221188789130785.
Base: 0896cfcb63056b23ae21e1eabacd97244ef562fe (descends from shared763ad45).

## Implemented behavior

The existing PinkhaDOCXExport writer now opts into the original immutable image payload.
It emits actual inline DrawingML pictures, media parts, image MIME declarations and relationships
for the body and original footnotes. Each block has a unique drawing/media identity even when
multiple blocks reference the same native file object. Original provider-returned PNG/JPEG bytes
are embedded unchanged. Native file names are display/provenance metadata, never ZIP paths.

Native paragraph direction, alignment, indentation, citations and note markers remain on the
existing paragraph path. Images fit the A4 content rectangle without cropping or upscaling and
retain their aspect ratio. Native IDs, file names, original dimensions and provider-returned
provenance are retained alongside the existing custom XML. Text-only exports keep the same
ten parts and add no image namespace, relationship or media declaration.

The original ImageIO validation is retained. A real negative test demonstrated that ImageIO
reports a PNG truncated before its final IEND as complete. The image model now additionally
requires the fixed PNG IEND or JPEG EOI end framing; it does not implement a codec, transform
content or relax single-frame/upright restrictions.

## Actual native verification

Original full PinkhaKit Swift package; unchanged Package.swift/Package.resolved;
TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea.
Mac1, macOS27.0 / Xcode27.0, isolated cache, jobs2.

- R1, 21:07:55 UTC: 6 methods executed, 5 passed / 1 failed. The failure was incomplete-image admission.
- Focused diagnostic, 21:09:42 UTC: original failed method reproduced specifically for truncatedPNG.
- R2, 21:10:32 UTC: same six methods passed, zero failures, with an additional truncatedJPEG control.
- All 213 recorded Swift/JSON/lock input hashes remained unchanged during each six-method run.
  This count is the recorded source selection, not a claim to enumerate all SDK/compiler inputs.
- R2 log SHA256: d5d567a40ea8b87287cf99c0b4dca1162791f5701b65ff65ad2c5026c8d53608.
- R1 and diagnostic failures remain retained; no existing test assertion was removed.

The six methods cover original bytes and exact metadata, incomplete/unsupported/rotated input,
format capability and structural refusal, body/image-only footnote relationships, actual XML
well-formedness, aspect-fit dimensions and indentation, unique drawing IDs, and text-only output.
Generated body/footnote XML and PNG/JPEG parts are retained.

## Remaining gates

The six-method result verifies original Core/ImageIO/DOCX parts, not the complete ZIP adapter,
Microsoft Word rendering, mounted image capture, full UIKit app or device acceptance.
The next acceptance step exercises the unchanged native ZIPFoundation export adapter.
PDF images are owned and tested by the parallel PDF worker. Existing PDFKit mixed-copy and
cross-format RGB failures remain open. Other orientations, animation and unsupported attachment
presentations remain explicit refusals rather than silently dropped content.
