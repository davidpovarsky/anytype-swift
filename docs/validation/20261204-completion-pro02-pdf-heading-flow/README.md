# Original PDF heading flow — 2026-12-04

## Product change

The original CoreText paragraph layout could leave a title or heading alone at the bottom of a page. The first paragraph of its section then began on the next page. The retained native baseline demonstrates the problem with a short heading, a native title, and consecutive heading levels.

The PDF writer now marks native title/heading paragraphs with private layout metadata. Before placing a heading on a partly filled page, it measures the complete consecutive heading group and the first following body line using the original cached paragraph framesetters. When that group fits a fresh page but does not fit the current remainder, the writer starts the group on the next page. A long body can continue normally.

A group too large for an entire page retains the original incremental layout. Continued headings and an empty current page never defer themselves. Cancellation checks and CoreText's original work limits stay active. The original glyph drawing, note annotations, URL geometry, checkbox prefix, and source text are unchanged.

## Actual native qualification

Exactly one new method was selected: `PinkhaAuthoringExportTests/testPDFKeepsHeadingWithFollowingNativeParagraph`. It runs four cases through both the modern and forced legacy native PDF structure paths. All artifacts are real generated PDFs read with CoreGraphics and PDFKit.

| Case | Baseline | Candidate |
| --- | --- | --- |
| Short heading | Heading on page 1; body on page 2 | Heading and body on page 2 |
| Native title | Title on page 1; body on page 2 | Title and body on page 2 |
| Consecutive headings | First heading on page 1; body on page 2 | All headings and body on page 2 |
| Oversized heading | 5 pages; body begins on page 4 | 5 pages; body begins on page 4 |

The bounded baseline had **1 method / 12 expected failures**. The same test source with only the writer changed passed **1 method / 0 failures** on 2026-12-04 at 15:25:46 UTC. Both source manifests contained 86 inputs and were stable before/after. Baseline raw log SHA256: `b250f82c70c84d6f0e6a659b9f2de1b59b7ed640f36c14b7171adbb237d46549`. Candidate raw log SHA256: `017de768020c312b5308bd592a606285e35e859efdb9e82e7616d96b58dbb00c`.

Each generated document also verifies the original heading URL, two reciprocal footnote destinations and exact hit selection, original Hebrew/niqqud in full ActualText, complete ParentTree/MCID ownership, complete unique ending text, and unchanged source text. The original and corrected page placement was visually checked from native PDF rasters. Initial bounded reproduction artifacts and all red/green source snapshots remain retained.

## Scope of the evidence

The package is the retained original authoring component graph using CoreText, CoreGraphics and PDFKit with Xcode 27.2 on Mac. It includes the exact qualified checkbox model and DOCX writer from the integrated cohort; their hashes appear in `qualification.json`. This branch changes only the PDF writer and its new focused method. The other component inputs are dependencies, not changes to this branch.

The receipt does not close complete App builds, native adapter UI acceptance, iPhone/iPad checks, Word UI, SDK, or distribution gates. The known mixed Hebrew/Latin/numeric PDFKit continuation-copy failure remains open. The unaccepted outline experiment is excluded. No accepted suite was replayed.
