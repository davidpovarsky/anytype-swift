# New source and queue component qualification — 2026-12-01

These receipts cover only the newly introduced source-v1 wire contract, exact route admission, targeted operation queue, and opaque workspace identity. They do not qualify the new original renderer or advertise source-v1 native runtime availability.

- Frozen source: 842131109b43bcdeb14027a7355a13dc44de681c.
- R1: one Engine route test passed. The Host phase stopped before compilation because its tracked resolved file pinned an older TorahInspector revision than its existing manifest required. The failed phase and original lock are retained.
- R2: the original Swift resolver selected the manifest-required TorahInspector 6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de; five Host contract tests and two SDK queue tests passed. The Engine case was reused without repetition.
- R3: only the new ordinary-import opaque workspace test ran against 247c9dd79b6a66c93f0c7d512319dcec1a046312 (upstream 4cd9e68390b32ca54a789289f258d568be1e53ef). It passed in 0.007 seconds. The preceding eight cases were not rerun.
- Swift 6.4, arm64 macOS 27. Four compile jobs and the existing .build-sdk cache. Exact commands, locks, source hashes, result inventories and resource readings are in the receipts.
- Zero native binary builds and zero native runtime invocations in these component gates. The separately recorded original macOS SDK runtime probe uses source 4b2ca079 and frozen native d5279.

The closed ZIP files in archives.json retain exact original logs and failed inputs on both Mac and Google evidence storage. The source is Git-backed; the archives are evidence, not a second source checkout.
