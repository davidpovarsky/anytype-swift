# Original document titles in exported filenames

Task: 1221241530544072. Base: 83eac610282470663ef9ae493070ee4576f07d49.
Source grant: 53d68ff76a22376e2f4abb12a93e60f2b6c8dcc49c9949eea7354a3d3abfc9d8.

The original authorized capture already supplies `after.details.name` → `snapshot.title`.
The native adapter previously saved every export as Pinkha.pdf or Pinkha.docx; the original ShareLink uses that URL.
This change uses the document's title for that file component.

## Behavior

Only the two output-name expressions in the original adapter change. A small PinkhaKit helper trims outer Foundation whitespace, replaces path separators/colon and Unicode control or line-separator scalars with a visible hyphen, and retains a complete extended-grapheme prefix. The total component is at most 240 UTF8 bytes, including the format's controlled extension. Empty or dot-only bounded stems, and a first grapheme too large to fit, retain the original neutral Pinkha fallback.

Ordinary Hebrew, niqqud, decomposed text, emoji joiners and variation selectors retain their exact bytes. Literal percent sequences are not decoded. A title's existing suffix remains title text: Report.PDF exported as DOCX becomes Report.PDF.docx. The final extension always comes from the actual format.

Each export still gets the original UUID directory. Identical or sanitization-colliding titles therefore remain separate files. The immutable snapshot/title/body, writers, ZIP parts, atomic writes, cancellation and original cleanup are unchanged. There is no UI, provider, persistence, package or PBX edit.

## Prepared validation

- Twelve original PinkhaKit tests cover the filename contract and byte/grapheme boundaries.
- Two genuine original-adapter methods cover eight PDF and eight DOCX exports, including different titles, duplicate/colliding titles, literal percent text and fallback names.
- The native fixture uses only original APIs and can first run against the unchanged original adapter. Every DOCX part is compared byte-for-byte to the original writer's parts. PDF comparisons retain both complete unmodified files, compare whole native pages and record generation metadata without rewriting it.
- Full actual output files, source inputs and comparison evidence are kept as XCTest attachments before cleanup of fixture-owned UUID directories. Later exports must leave every earlier returned file byte-identical.

**All runtime, grammar, native baseline and candidate results are NOT_RUN.** No Mac stage or native execution is allocated. The source-only inverse and Git membership checks do not establish App execution. A baseline/candidate runner remains explicitly unbound.

Punctuation 2 FAIL / 20 assertions, copy804, color69 and full document/App/Word/device gates remain open. See source-plan-r1.json for exact scope, provenance and the prospective native sequence.
