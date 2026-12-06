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

Status: candidate SOURCE_ONLY; native candidate NOT_RUN.
