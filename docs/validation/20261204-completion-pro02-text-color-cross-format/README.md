# Original text-color cross-format fixture — actual qualification

## Status

The exact new artifact/adapter case was compiled and executed by the root runner on the retained original 95-input component graph. Its result is **FAILED: 63 PDFKit foreground-color assertions, zero unexpected failures, one test method**. No assertion was relaxed or skipped. A separate read of the same PDF through the installed Apple-native raster APIs found the intended paint colors in the measured regions; this does not waive the attributed-copy failure. See `qualification.json` for the source and outcome bindings.

`source-preparation.json` remains the unchanged historical **NOT_RUN** record from before execution. Mounted original snapshot capture, original UIKit palette resolution, full App, Word/Pages, device and accessibility acceptance remain separate.

The input cohort is the normal merge of shared `f1dd886063636608c6928251d5da453c0c8d962a`, qualified DOCX foreground leaf `0cabc8040ec770b7c9adb935df70bd589fc82499`, and frozen PDF foreground leaf `15787205a358a284acdc062b9f631a20f91da8be`. Coherent source before adding this fixture: `6f7bfdff421ada78dd7abb50a55dbe18514a2a7c`.

The existing PDF attribution gate is **FAILED**: the original PDFKit selection for the first synthetic note ordinal is one U+0031 with blue foreground, while the actual original Apple-native raster paints that ordinal black. Both retained modern and legacy outputs show this distinction. The new fixture retains its black return-label assertion; it neither skips nor redefines that requirement. The previously invalid nonadjacent anchor fixture and all actual historical failures remain retained in the PDF lane.

## Observed native result

The first runner stopped before XCTest because its observation policy rejected a successful Swift version command's exact nonempty driver-banner stderr. The reviewed successor admitted only that exact successful stdout/stderr pair; all resource, ownership, input and test-selection gates remained unchanged. The second runner executed the unchanged fixture at `2026-12-04T23:07:48Z` and retained all 14 actual artifacts and both raw outcomes.

The color failures are grouped as English (18 RGB-channel assertions), CELLLINK (14), pointed Hebrew (14), the first synthetic return label (3), and the original external-link selection of CELLLINK (14). The external-link observation repeats the same original cell, so it is not an additional independently failing word. The raw per-unit records preserve the exact selection strings, UTF-16 values and colors. Every other executed assertion emitted no failure in this bounded case; the case itself remains failed.

An artifact-only `osascript` reader used installed PDFKit/CoreGraphics/AppKit to draw this exact saved PDF at 4×, without a new PDF or Swift/clang invocation. The measured English, cell-link and pointed-Hebrew regions have the intended green/red/green paint, and the first return label has neutral black paint, while the PDFKit attributed values remain different. Pixel counts include the explicitly recorded neutral table-header background. This is not proof of an internal Apple mechanism, per-glyph/full-page fidelity, or broader copy/Word/device acceptance. No renderer or source correction is claimed.

## New acceptance case

`PinkhaNativeTextColorCrossFormatTests.testSameOriginalSnapshotPreservesColorsTextTableAndReciprocalNotesInDOCXAndPDF` passes one immutable valid `PinkhaDocumentExportSnapshot` through unchanged `PinkhaNativeDocumentExporter.export(_:format:)` for both formats.

- The original ZIPFoundation path creates the DOCX. The test unzips it and compares every complete OOXML part byte-for-byte with `PinkhaDOCXExport.parts`; no hand-built replacement archive is used.
- Two anchor fragments are adjacent before the table carrier. The final fragment begins green and ends blue; an independent second reference begins uncolored and ends blue. Assertions distinguish START color from final glyph, earlier fragment and following text.
- Colored Hebrew with niqqud, Latin, an astral emoji, hard break, inline traits, an editable physical-order table and an original external source link remain in the same snapshot.
- Real PDF annotations must give two exact forward/return pairs and preserve the source URL. The actual PDFKit UTF-16 units and sRGB foreground values are recorded before color assertions, including the open synthetic-label discrepancy.
- Source IDs/text, inline metadata and table identities are checked without normalization. Original PDF ActualText and the native structure validator are inspected separately from PDFKit copy behavior. Color-font pixels are not asserted to have a single monochrome foreground.
- A fresh DOCX projection after PDF export must still equal the initial complete part dictionary.

The case has exactly one test method. Helper code reads artifacts only; it does not replace a native provider, mapper, exporter, owner, ZIP adapter, renderer or store.

## Required execution custody

Root retains native scheduling and final intake. Before any run, bind the exact committed fixture, original native ZIP adapter, original package/dependency graph, both writers/model and the actual toolchain. Use the existing isolated original component graph and current capacity/ownership gates. No source transition or native dispatch has been authorized by this source preparation alone.

For an actual evidence run, set the existing `PINKHA_AUTHORING_ARTIFACTS` destination to a fresh owned directory. The test preserves the DOCX, PDF, every unzipped part, source/ActualText/PDFKit text report and per-unit PDFKit color report. Preserve every failure and distinguish a component result from original App or mounted acceptance.

## Scope and ownership

Asana child: `1221187202615869`. Root explicitly handed sole fixture authorship to the actual `original_ui` worker and retains review/integration. Authorship handoff comment: `1221187505184275`.

Only the new test path and this scoped documentation are authored here. All original product files, dependencies, producer contracts and source-map pins are unchanged relative to the coherent input cohort. The fresh ownership audit retained one unreadable historical docs subtree as **UNKNOWN**; the new fixture allocation is established by exact index/path evidence and the explicit current sole-author handoff. No permissions were changed.
