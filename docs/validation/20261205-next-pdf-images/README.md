# Original PDF image export — 5 December 2026
Conversation conv-255b921ab603498188a57fe1ea49dfdb. Worker agent-ebb7b5e133444fe2b05edab1e3730b6d.
Base 0896cfcb63056b23ae21e1eabacd97244ef562fe, shared ancestor 763ad45fa92fa2d0d42663c9a2bf21d5dfc35533.
## Source implementation
The original PDF writer consumes the immutable original-provider image payload, decodes it with ImageIO, lays out each image atomically with its aspect ratio, preserves native alignment/RTL indentation, and emits a real CoreGraphics image and a Figure element with the captured filename as alternative metadata. Images work in body and footnote positions. No invented text, hidden text overlay, image store, provider, SDK or native owner is introduced. Ordinary pages without images retain the original draw path.
The existing legacy completion helper additionally admits only Figure elements with string Alt and no ActualText. Its original parent/xref/page/MCID/reference constraints remain; unsupported structures still fail closed.
## Acceptance
Source-only at initial publication. Four new original package XCTest methods are NOT_RUN. They cover PNG/JPEG dimensions/pixels/orientation/alignment, tall atomic pagination, neighboring native tables and reciprocal footnote links, and forced legacy Figure completion with negative Alt refusal and identical pixels.
Existing PDFKit mixed-copy and cross-format RGB failures remain OPEN and are not changed or waived. Whole App/device capture/Word/TestFlight acceptance is not established.
