# Original PDF page-versus-selection attribution

The planned distinguishing native observation has now executed against the
retained original PDF998. Erroneous foreground and font ranges already exist in
PDFPage.attributedString; token and annotation selections reuse the same ranges.
This rules out selection-only remapping for these observed failures.

The page string, attributed string and numberOfCharacters all cover107 UTF-16
units. No Unicode, indices, bounds or colors were normalized. Thirteen original
samples reproduce their exact old RGBA values, including63 RGB-channel
mismatches at the original2/255 tolerance. This was artifact reading, not the
four original tests; their historical69 failures remain open.

| Page UTF-16 range | Copied text | Attributed font/color |
| --- | --- | --- |
| 34–35 | first two Hebrew units | AppleColorEmoji / blue |
| 37–43 | Hebrew plus initial E of English | Helvetica-Oblique / green |
| 44–49 | remaining nglish | Helvetica then LucidaGrande / blue |
| 59–67 | pointed Hebrew cell plus space and C | Helvetica / red |
| 68–75 | ELLLINK and line feed | LucidaGrande / green |
| 93–94 | synthetic return marker1 and line feed | LucidaGrande / blue |

The prior paint observation covered eight bounded regions only; this reader
does not broaden that paint claim. No whole-page or per-glyph fidelity is inferred.

## Exact execution

Mac1 M4, original Xcode27.0/Swift6.4/PDFKit. Started17:19:44.528 UTC,
exit0 at17:20:22.590, independent closure17:20:50.536: PID/PG51389 absent.
PDF and reader hashes unchanged. Preflight available14,145,404,928B,
pressure1, disk842,597,359,616B; forecast1GiB RSS/0.1GiB NEW.

The196,691-byte trace contains full strings/UTF-16, foreground/font runs,
all character bounds and every token/annotation selection and native page range.
Exact reader and summary are committed here. Original artifact, trace, logs and
entry/result/closure receipts are retained in the archive in observation.json:
  /mnt/development/projects/evidence/pinkha-yael-v5-56df3cb9/

Input archive closed-cross-format-color-d20-r1-r2-20261204.tar.gz,
SHA5bb563eb51766a7569079d31b0129796b4add96318beb48dfe79f928f0a5e6ca.
Independent original paint archive
SHA023bf742c0d5916ea257c32fc2bbc0f861b206fdbbe2a59c898e48a87f3bfa98
was also verified. No original artifact changed.

## Product boundary

No product or existing fixture changed. An early insertion-offset hypothesis
was rejected: matching.reversed() already inserts from the end; Forward2 is
black in the original output. Palette/default changes cannot address the
observed page-wide font/color mapping. Previously rejected visual-run
isolation, logical-run reordering and run layers were not repeated.

Any later renderer change still requires all four unchanged original tests,
copy, geometry, structure and paint preservation. The accepted PDF writer keeps
color opt-in disabled until the actual gate qualifies. A local diagnostic-summary
label lookup was corrected before any Git writes; original traces and tests
were unaffected.

APIs checked against installed original SDK headers and Apple:
https://developer.apple.com/documentation/pdfkit/pdfpage/attributedstring
https://developer.apple.com/documentation/pdfkit/pdfselection/attributedstring
