# Original PDF inline construction — accepted source and evidence

Conversation: conv-255b921ab603498188a57fe1ea49dfdb. Worker: agent-ebb7b5e133444fe2b05edab1e3730b6d.
Source: ad69ec9e03197ad592435f3509d77150720ab9e9. Branch: codex/chatgpt-wave15-next-pdf-inline-20261205.
Original test: 786ec59720d66e171cbdbbb24c28e6432af24409, byte-exact SHA256 bbf4d642697d29ed43299ba705a30caf3be6f78391b781567e6a8e1919280209.

## Change

The PDF writer sorts opening and closing span events once, maintains a count for each raw style bit, and keeps the original first active link in a lazy minimum heap. It retains the union of overlapping styles, unknown high bits, reopenings, and source-order first-link precedence before reserved marker filtering. Every original UTF16 boundary is still emitted. Fonts are reused within a block only for identical complete style sets at the same original size.

Source validation and its original range-before-URL error order remain intact. Paragraphs, source hard breaks, CoreText layout, glyph emission, image placement, annotations, footnotes, and document structure use their existing implementations. No test assertion changed.

## Source and ownership

Root allocated this scope after the image/legacy delivery. Fresh Asana, Development Heartbeat, GitHub refs and live own-source/process checks preceded implementation. Old owner sources remain untouched. The source composes accepted image/legacy 12d81 and its evidence leaf 0d6 with root ImageCore/DOCX eba9, including the PNG IEND/JPEG EOI guard. A bounded shallow fetch established common parent 0896 before a normal merge; no force or unrelated-history override was used.

Mac1 temporarily failed new process launches with errno35. The same agent continued in its isolated Mac2 repository. No foreign process, host limit, permission or service was changed.

## Actual native validation

The original full PinkhaKit Package.swift and Package.resolved were used, with original clean TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea, Xcode27.2/Swift6.4.2, isolated scratch and download/module caches, and two compile jobs.

1. Before optimization, c2971da500d5c29e303311f7e1dfdf81b1137585 ran the previously failing original overlap control. PASS, 1 method, both modern and legacy paths. All223 recorded inputs remained unchanged. Its formerly unreached invalid-scalar and range-before-URL checks now ran and passed. Log SHA256 6ca946761b7939486d0e69c9a5521b6c93d8911925c010f501d3417923ad2f8d.
2. Candidate ad69ec9 ran the unchanged entire PinkhaPDFInlineConstructionTests class. PASS, 2 methods, zero failures, all223 recorded inputs unchanged. Job6258 terminal at2026-12-05T21:48:21Z. Log SHA256 1018e09fa010c296d0857d2f55bb70b8cbb56ed1940cf4388522992f898d3ea9.
3. An independent readback compared all six1024/4096 stress artifact JSON signatures to the retained original baseline, the modern control to both the original and current pre-optimization control, and the legacy control to its current pre-optimization control. All nine comparisons are exactly equal. These signatures cover full pixels, extracted text, structure and links.

The original stress test retains every source token/order, whole-document page/folio and structure checks, annotations, source immutability, and fixed raster signatures. The overlap control retains bold/italic/code and unknown bits, original first-link masking, Hebrew/niqqud, emoji/decomposed accents, native footnotes, and invalid-input error ordering.

## Diagnostic complete-export timings

| Span count | Retained baseline median seconds | Candidate median seconds |
| --- | ---: | ---: |
|1024|0.321953292|0.665959459|
|4096|4.628129625|0.665436292|

Each median uses three unchanged test repetitions. The candidate was measured under independently observed severe host pressure (load629 at21:46UTC); compilation took374.88seconds while the two test methods took11.54seconds. The retained baseline used the historical component graph; the candidate used the original full package. The1024 case was slower, while4096 was faster. These are diagnostic local Debug complete-export wall times, not isolated constructor measurements, a fixed speedup guarantee, an App benchmark, or a release gate.

## Evidence and remaining scope

candidate-result.json and comparison.json preserve exact source, input count, native result and measured times. packet-receipt.json identifies the closed, re-read source/log/PDF packet. It contains the retained historical baseline and failure, current pre-optimization control and candidate phases, exact current223 source inputs, original unoptimized writer, unchanged test and runner scripts.

PDFKit mixed-copy and strict color63 gates, native capture/App flow, iPad/iPhone, whole-product performance and release gates remain separate and open. Parent owns integration and archive upload. The image source branch remains frozen.
