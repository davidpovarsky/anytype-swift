# Original CSQLite PIF build failure — bounded owner handoff

The actual original App at `b843d8e5d95603e060c621065b41a34adc58a6f9` failed before Swift compilation on Xcode 27.2, after the real 80-pin graph resolved and the original Hanlin `73ff7415a09fa4884ac7dc7447e9a76a6b5c8548` installation closed.

The current graph contains CSQLite, including the project/workspace membership. It is a system-library aggregate with no product. The failing dynamic Persistence BuildFile points to that aggregate as if it were a linkable framework; the dynamic AI_Hanlin variant has the same edge. Only Hanlin declares CSQLite in the selected 120-project graph. Maktabah does not.

`diagnosis.json` separates observations, inference and the requested original-producer repair. `pif-graph.json` retains exact target, project and workspace identities and file hashes. `source-declarations.json` retains the actual original declarations, generator rules, module maps and imports. `terminal-inputs.json` preserves the closed build and resolution receipts and exact source HEADs.

The original generator correctly preserves `systemLibrary`, `pkgConfig` and automatic library mode in the inspected rules; it does not itself emit the failing Xcode PIF. The minimal remedy must be owned by the original Hanlin producer and qualified against this actual dynamic App graph. No SDK, source, target, PIF, cache, resolver or build was changed or started by this diagnosis. SQLite capability must remain present.

The actual Apple Simulator SDK has a public SQLite3 module. A producer-owned platform-specific import/dependency route is one concrete candidate to evaluate, not a validated fix. Fixing only Persistence may leave the AI_Hanlin dynamic edge. The existing full App build and affected runtime gates remain pending; there is no new PASS claim.
