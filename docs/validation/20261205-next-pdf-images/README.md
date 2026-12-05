# Original PDF image export — 5 December 2026
Conversation conv-255b921ab603498188a57fe1ea49dfdb. Worker agent-ebb7b5e133444fe2b05edab1e3730b6d.
Base 0896cfcb63056b23ae21e1eabacd97244ef562fe, shared ancestor 763ad45fa92fa2d0d42663c9a2bf21d5dfc35533.
## Source implementation
The original PDF writer consumes the immutable original-provider image payload, decodes it with ImageIO, lays out each image atomically with its aspect ratio, preserves native alignment/RTL indentation, and emits a real CoreGraphics image and a Figure element with the captured filename as alternative metadata. Images work in body and footnote positions. No invented text, hidden text overlay, image store, provider, SDK or native owner is introduced. Ordinary pages without images retain the original draw path.
The existing legacy completion helper additionally admits only Figure elements with string Alt and no ActualText. Its original parent/xref/page/MCID/reference constraints remain; unsupported structures still fail closed.
## Acceptance
Source-only at initial publication. Four new original package XCTest methods are NOT_RUN. They cover PNG/JPEG dimensions/pixels/orientation/alignment, tall atomic pagination, neighboring native tables and reciprocal footnote links, and forced legacy Figure completion with negative Alt refusal and identical pixels.
Existing PDFKit mixed-copy and cross-format RGB failures remain OPEN and are not changed or waived. Whole App/device capture/Word/TestFlight acceptance is not established.

## Native R1 and source correction

Original package/fc4 on Mac2 at c79c21a compiled and ran four methods: FAIL, nine assertions (one unexpected), all 220 inputs unchanged. The receipt and original log/artifacts remain retained under /Users/m1/builds/pinkha-next-pdf-255b921a/native-r1.

The actual modern CoreGraphics setter emits /AltText; the older native API emits the standard /Alt. The public SDK exposes only alternativeText for this attribute. The successor keeps the strict /Alt requirement and adds a narrow incremental correction of only proven Figure dictionaries in the writer-generated, already complete modern tree. All original bytes are retained as a prefix; no text, drawing, image or link stream is rewritten. Unknown trees, ownership, conflicting/missing alternatives, repeated MCIDs and unexpected image counts fail.

Two new test-fixture errors are corrected with the original negative intent preserved: bitmap storage coordinates are converted to PDF coordinates, and the missing-alternative fixture matches /Alt followed by its string instead of the unrelated /Alternate ICC key. Original RGB/copy gates remain open. R2 is not yet executed at this source commit.

## Native R2

Two methods passed: atomic tall-image pagination and direct native Figure metadata/pixel/negative controls. Two methods failed at the new modern canonicalizer's stricter assumption that every xref slot is populated. The retained original Hebrew fixtures prove one unreferenced reserved zero-offset slot in each (aligned id7, table-note id14). The successor keeps the all-reference resolution gate, parses populated objects, and marks only proven unreferenced holes as free entries in its incremental xref. R3 will rerun the two affected methods; no other component success is inferred.

## Native R3 and accepted image scope

The two affected methods pass at fb95177930 (0 failures); all 220 original-package inputs remained unchanged. Together with the two unaffected R2 passes, these scoped component checks cover native PNG/JPEG pixels, upright orientation, right RTL indentation, exact Figure identity, no invented selectable filename text, atomic tall-image pagination, neighboring table content and both reciprocal original note links on modern and legacy paths. They do not establish full-App capture, RGB attributes, mixed copy, iPhone/iPad, Word or TestFlight acceptance. A further negative fixture now keeps a real /Info reference while setting its xref slot to zero: it must remain rejected.
