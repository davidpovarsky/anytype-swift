# Native indentation export — source leaf, native execution pending

**Status: SOURCE_REVIEWED_NATIVE_NOT_RUN.** This isolated leaf preserves reviewable source and proposed tests. It is not accepted into the shared branch and does not claim a native build or a passing product test.

The source base is `1952da1373d15b33006c2b55eef3cc1a3eb10e75`. The six source/test files and every exact SHA256 are recorded in [SOURCE_SCOPE.json](SOURCE_SCOPE.json).

## Product change

The transient export block gains source-compatible `indentationLevel` and `indentationPoints` fields, both defaulting to zero. The existing throwing validation boundary rejects negative levels and negative or nonfinite points. A shared internal helper subtracts a footnote root's indentation, with a zero floor for original metadata boundaries.

The native adapter obtains both values from the original `EditorCollectionFlowLayout.blockLayoutDetails` implementation. It passes content blocks from the already validated complete document tree. The existing unique-ID, reachability, repeated-node and depth guards run before the original indentation builder. This retains Anytype's native ancestor rules, including its quote and callout spacing, without introducing a second hierarchy or copying layout constants. Complete export retains authorized closed-toggle descendants.

The original CoreText PDF layout narrows each paragraph's available frame and moves its leading edge according to paragraph direction. Body blocks retain their original offset; footnote roots start at the note margin and descendants retain relative indentation. Heading fitting uses the same available geometry, and an inset that consumes the full text width is explicitly refused. The new metadata covers citations and the paragraph terminator as well as the source text.

The existing 6,472-byte section from `func lineRenderer` up to `func listPrefix` is byte-identical to the base, including drawing, link and strikethrough code (SHA256 `a121b3bb6429fe9af306decd6b624856d9bafb909134ad27a34d581c8b5fc027`). This source comparison does not establish rendered equivalence.

## Coordinated dependency

The separately owned DOCX candidate has SHA256 `a9252263a03cb3921f35e6916796282d0532e8251b25307cede825af5428b9cb`. It is included in the private original-component staging graph, but not in this source leaf. Coordinated acceptance must use that exact candidate or a documented successor, with this exact model and PDF source. The leaf must not be taken as complete nested-list support independently of the DOCX work.

## Tests prepared; none executed

Three new model methods cover defaults, relative note indentation and invalid geometry. Two focused PDF methods cover Hebrew and Latin leading edges, nested numbered and checkbox paragraphs, quote ancestry, URLs, long footnotes, reciprocal note navigation, original text and structure, and unusable widths. Two application-source methods exercise the original native conversion/layout path and complete closed-toggle capture.

The original component packet contains 89 input files. All 88 donor inputs were checked against the earlier closed source manifest before the scoped overlays and one new core test file. The packet has 94 regular members, is 293,439 bytes and has SHA256 `9955ef093f4e71feb92bd5bdbaa6dfbc5e568cc9ad1e5ce2d4edbf42b34b5c84`. It contains a baseline PDF writer and a separately preserved candidate for a controlled baseline/candidate run.

At this checkpoint the native hosts could not spawn the requested process and returned `Resource temporarily unavailable`. **No indentation parser, compiler or test process was launched.** The five focused component methods and two App methods therefore have `NOT_RUN` status. Source review and `git diff --check` are the only completed validations of this leaf.

## Remaining acceptance

Run the new focused methods in an isolated original component graph after resource admission, preserve baseline failures, then change only the PDF candidate for the paired run. Retain source manifests, raw logs and real artifacts. Complete the original App projection checks and the separately owned DOCX qualification before coordinated intake.

Existing mixed Hebrew/Latin/numeric PDFKit continuation copying, Word UI behavior, full application/device testing and distribution remain open. Prior successful checkbox and heading tests are not reclassified as evidence for this unexecuted change.
