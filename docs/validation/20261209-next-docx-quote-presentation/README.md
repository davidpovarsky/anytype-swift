# Original DOCX quote presentation

The original native quote uses bodyRegular with an accent100 leading marker. The existing DOCX Quote style instead made all quote text italic and omitted that marker. This continuation changes only two existing writer fragments: it removes the Quote style's unconditional italic properties and adds a physical paragraph border on the original resolved leading side.

Explicit italic remains supplied by the original native inline marks. The existing DOCX Normal typography and 18-point quote margins remain unchanged. The marker maps the native two-point width to w:sz=16, its opaque original #377AFF color, and the original 15-point structural marker-to-text gap. Existing paragraph direction and alignment, native ancestor indentation, run boundaries, UTF-16 ranges, colors, links, real footnotes, citations, tables, images, media reuse and all refusal/cancellation paths stay intact.

## Original source and fixtures

The normal isolated branch starts at 8eee708d2ce928dce3024623116681f9a0fd1ac7. The fixture-only baseline and writer candidate contain the same new eight-method genuine PinkhaKit fixture. Every existing fixture remains byte-exact, including Callout10, PropertyOrdering10, MixedDirection9 and ImageReuse9. The complete inverse proves the two original writer changes and the full new fixture; the conservation record rehashes every protected original.

The eight methods cover inherited regular styling versus actual italic runs, all original direction/alignment combinations, native decoration and nested indentation, rich text/RGB/links/supplementary UTF-16 boundaries, two real semantic footnotes with a quoted child, neighbouring native tables/checkboxes/lists/Callout plus actual ImageIO image reuse and complete canonical payload, exact controls/tabs/CRLF/combining text and preserved refusal paths, and every paragraph of a 512-quote document. They invoke the original exporter. There is no alternate writer or replacement target.

## Evidence boundary

This is source delivery. Swift compilation, Native XCTest, Word rendering, original App capture, PDF, device and TestFlight are NOT_RUN. The XML checks do not establish pixel parity or Word's joining/wrapping of adjacent paragraph borders. No expected baseline PASS or timing claim is invented.

Task: https://app.asana.com/0/0/1221307022823563

The current source commitment is 160 MiB disk / 256 MiB RAM, Native 0. The original finite three-host audit is closed. Its two unchanged historical dirty writers and every unknown/missing or truncated registration remain protected; this is continuation of the current owned Git writer only. Raw foreign registry and authority material stays private.
