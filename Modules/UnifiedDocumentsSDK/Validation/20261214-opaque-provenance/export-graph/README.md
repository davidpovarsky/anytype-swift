# Integrated export dependency graph

Commit `bc8057e592cfe3b933c3173d0993ee6749b791f5` changes the indirect PinkhaKit dependency through PinkhaAnyHost/PinkhaAnyIntegration. The exact delta is the export snapshot source and its new identity tests; all 825 integrated module files were verified.

The seven provenance/opaque methods executed again on that graph: 7 PASS, zero failures, exit 0, 11.942 seconds, no timeout. The unchanged three pins, exact command, original log and process closure are recorded alongside. This source-dependent rerun is distinct from the previous d9a999c result. Evidence-only intake needs no product rerun.

Full archive retained on GCP and Mac: `ud-export-graph-evidence.tar.gz`, 48,531 bytes, SHA-256 `890cfe4106c06c76492ab90577c4d94340a18cf6ca86bd83d27ba5695c56b4ef`. The full source manifest is inside the archive, SHA-256 `b3801e2f7790965bd14f610e7a48fbac8674b8ccfe02392a0da35304a183ae0d`.
