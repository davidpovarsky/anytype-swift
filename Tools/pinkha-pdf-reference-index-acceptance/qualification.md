# PDF reference-index corrected native control

Original control72e460fb failed before export on23:02:49UTC because this new
fixture supplied overlapping semantic markers. The ORIGINAL model rejects those;
the model and production validator are unchanged. Native log SHA
7aba335ddce6e374e8e234e73623032f08593bd7114d97c15ae79d64f46dd7db and all233 stable
inputs are retained. No candidate index native run occurred.

The corrected control explicitly asserts overlappingMarkers rejection, then
exports legal adjacent ALPHA/BETA/GAMMA references after a Unicode/list prefix.
The original multi-block final table fragment, Hebrew/niqqud/decomposed Unicode,
full raster/text/structure signatures and reciprocal destination checks remain.
Control and candidate use exactly the same corrected test bytes and runner.
The writer in this commit is unchanged c23c39d7; only after native control PASS
will the separately owned c35253e0 index delta be applied and checked.

Status SOURCE_ONLY / corrected native NOT_RUN. Color gates remain separate.
