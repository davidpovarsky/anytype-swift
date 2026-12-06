# Original DOCX reference lookup
Root conv-255b921ab603498188a57fe1ea49dfdb / agent47d24.

One immutable per-block grouping replaces repeated full projection scans.
One per-paragraph offset grouping replaces repeated scans at every inline
boundary. Each grouping preserves original projection order. Native semantic
anchors, marker color sampling, source bytes, ZIP adapter and original inline
sweep remain unchanged.

The frozen full-output fixture60f2d54e tests128/1024/2048 references across dense
and distributed original blocks. The 2048 dense document uses2 legal1024-mark
blocks, retaining the original per-block bound. Every case runs3 whole exports,
checks10 exact parts, marker IDs/colors, links, all provenance and Unicode bytes.
The original footnote separator byte is asserted explicitly.
R1source5209 ran1 method with6 separator expectation failures,0unexpected;
its raw logs/full60parts/source/native bundle are retained. No acceptance was
inferred. Corrected baseline8ca06e and this candidate require the IDENTICAL test
and all60 output parts byte-for-byte; original6 color methods also remain gates.
Timing is diagnostic on a shared host, not a device or global speedup claim.

Historical publication status at d8be5e46: SOURCE_ONLY; candidate had not yet run.

## Actual native acceptance recorded 2026-12-06

Corrected baseline 8ca06ebca12e3fc8826c1c856a460f9564d74d48 passed the frozen
reference-cost method. Candidate d8be5e46f8a6c03c4fecd5a45b592be1325e7bcf then
passed 7/7 methods (the same method plus all six original DOCX color methods)
on Mac2, Xcode 27.2 / Swift 6.4.2, jobs=1. All 237 source inputs and all 417
original TorahInspectorKit fc4b0aca inputs remained unchanged.

The 60 complete DOCX parts were byte-identical to the corrected baseline; the
sole source difference was the immutable reference index in the original writer.
Candidate log SHA256 a459b8af4f29d3c9ab0146e7506b594ec0d7b98b78deb187a4c3812f8e9a02ff.
Exact comparison SHA256 0c661cf32086a3dc8fa652d6e0bd3105c378e4430f2ae6a29971b9da3f6b7ed1.

Closed packet pinkha-docx-reference-index-20261205.tar.gz is 26,530,727 bytes,
SHA256 f722d418e20a21b6405ff2eb238b047093dd4fdc6ffc31212df8a8975e110e84,
with 999 indexed files plus manifest, original source and actual native bundles.
It preserves the initial separator-fixture failures and candidate R1 preflight
timeout without crediting either as a passing run. The containing collection3f3fa0bb completed encrypted PUT and independent GET on2026-12-06 at00:18:42/00:18:50UTC; see docs/validation/20261206-next-qualified-union/archive-nine-receipt.json. Shared-host timings include a 142.6-second
outlier and do not establish a stable performance factor. Full App/device/SDK
acceptance is not claimed by these component results.
