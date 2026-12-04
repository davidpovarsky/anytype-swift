# Bounded deep native footnote acceptance — 2026-12-04

Task: [1221156973080301](https://app.asana.com/0/0/1221156973080301). Parent Stage 3: 1219882515725832. Root journal: 1221170360846664.

## Result and scope

The unchanged original footnote projection accepted a valid chain of **4,096 note-body blocks plus one native reference block**, preserving all block identities, native source order, child links, the single note ordinal and reference UTF-16 offset, and exact Hebrew/niqqud/emoji text. The new selected XCTest method passed with zero failures in **0.120 seconds** on the dedicated Mac. The input contains **170,926 UTF-8 text bytes**.

No defect was reproduced. **There is no product-source correction in this change.** The original recursive projection remains Git blob `6704c1795f11cbda6f79b471770d1d46361cf798`. This result qualifies only the bounded original component case above; it is not a general stack, memory, arbitrary-depth, native UI or device performance guarantee. The stress size was not escalated after the original passed.

## Original App capture boundary

Read-only follow-up inspection found that the current original App export/navigation capture adapter, `Anytype/Sources/Pinkha/Authoring/Native/PinkhaNativeExportSnapshot.swift` (Git blob `bf9c8e7544daf14d1018e6bf57db64d31fc1da7a`), starts its traversal at root depth zero and requires `next.depth < 256` in `project`. The new 4,096-body chain is accepted by the original public snapshot validator and footnote projection, but **is not a tree currently admitted through that App capture adapter**. The original adapter limit is unchanged.

The retained PASS therefore describes the exact native Mac component execution of the original projection. It does not establish App export/navigation acceptance at that depth, a deeper native editor capability, or a requirement to relax the original capture guard. No larger stress test or source correction followed this result.

## Exact source admission

The native baseline is based on shared commit `43adfbace9114b080439489523cbadf3d39510be`, tree `9d86f9e668a6dc5187ceb4f484770318552c15f2`. The only product-tree change is one new method in the existing `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaFootnoteDisplayV1Tests.swift`. All three existing accepted display methods remain unchanged and were not selected for this native execution.

The isolated component admits six original PinkhaKit source files, the existing test file with the one new method, and the fourteen original TorahInspectorCore source files at the production pin `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. Every dependency byte was checked against the prior accepted original Core manifest before staging. No replacement implementation, provider, storage, renderer, production package manifest or dependency pin was introduced. The focused `Package.swift` is an evidence-only admission manifest. The actual existing PinkhaKit test target already admits this test path.

The new method first calls the original snapshot validator, then the original projection. It checks the complete expected ID set and ordered ID array, number, anchor, reference identity/offset, every child array, and every `PinkhaSemanticText` value; that original type compares text by UTF-8 bytes. It also verifies the original source snapshot remains unchanged.

## Native execution and limits

- UTC: started 06:15:10; test executed 06:15:39–06:15:41; ended 06:15:41.
- Xcode 27.2, build 27B52; Swift 6.4.2; arm64 macOS.
- Explicit developer directory: `/Applications/Xcode_27.2.app/Contents/Developer`.
- Private workspace/cache: `/Users/m1/builds/pinkha-completion-footnote-depth-f3d749a0`.
- Build used two compiler jobs. The original default test stack was not changed.
- The own test process tree was monitored with a 768 MiB RSS ceiling and a 45-second execution ceiling. Neither guard intervened.
- Observed peak of the **whole Swift test process tree**: 434,765,824 bytes across 20 samples. This includes launcher/tool overhead and is not an isolated projection allocation measurement.
- One new method selected; one passed; zero failures. Original previously accepted methods and PDF/export suites were not replayed.
- All 23 staged inputs, including the admission manifest and runner, were unchanged through execution.
- Fresh 06:16:56 UTC readback found no remaining process in this owned workspace.

Exact commands, toolchain output, process IDs, limits, source paths, Git blobs and SHA-256 fingerprints are in `baseline-inputs.json`, `baseline-receipt.json`, `native-readback.json` and `run-baseline.py`. Raw logs are retained without rewriting:
- Native test log SHA-256: `2901a55003b1e88daffc7e660dcf0d952be3438f756cb63f8295fc51d2bed145`.
- Build log SHA-256: `b42acfed8b4b896ac253183d69e324bf2032295021eb10c67afbd310f1c2c9e4`.
- Input manifest SHA-256: `2aabe3b887a935c16feb1a4a0d3564274c1740fcf1f4070006eab120c07d3bad`.

## Ownership and remaining gates

Fresh canonical Heartbeat, Asana handoff, actual FINAL04 source/status/process checks and exact Mac source readback preceded assignment. The original FINAL04 root explicitly handed off source with no runner active; inactivity was not inferred from report age. The original UI/SDK/Research lanes and the root-owned PDF source/test workspace were excluded. The root's transferred export cache was not used.

Stage 3, physical original-editor acceptance, full release acceptance and both separately retained PDF conditions remain open. This focused acceptance does not resolve legacy PDF structure validation or the original modern PDFKit continuation-copy failure. No additional CI workflow was manually dispatched.
