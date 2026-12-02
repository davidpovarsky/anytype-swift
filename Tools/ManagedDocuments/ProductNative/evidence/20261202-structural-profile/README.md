# Structural native profile source checkpoint

The installed source is commit `bf808952250863fa09ad0ae2f0db3356336ce564`. It selects the separate `verified-unified-managed-structural-v1` artifact family for native source `5807ad5d23e7c842bb4c92e58dbee44f4823f2d7` and full source manifest `f25296bad3cd81466cc809f1267abc40297132549a050f63a215f1fd9e0eb8f8`.

`source-check.json` records Python syntax and exact full-manifest derivation. Those checks passed. Independent read-only review compared the new materializer, producers and six package selectors with the retained source061 pipeline; it found no blocking mismatch. Neither check compiled Swift, built an Apple native artifact, executed the runtime, or accepted the original editor.

`controller-input.json` identifies all 36 Git-derived files and the immutable 466,296-byte controller archive retained in `/mnt/development/projects/evidence/pro02-native-editor-20261201/managed-structural-5807-producer-input/`. The archive SHA-256 is `57cd0616a1c8e588ea98f0189921057b4c3f9a44f2d3d00a6ab93c29e79f9254`. The separate qualified source overlay remains in the unchanged v2 native freeze directory recorded in the input manifest.

The original source061 and d527 artifacts remain separate. The new path keeps a single ProtobufMessages Lib, existing exact linked-version checks, original source and dependency validation, and unchanged false runtime/UI qualification flags. Actual source materialization, Apple builds and consumer acceptance are pending at this checkpoint. Later immutable receipts must identify their own inputs and outcomes.
