# Original renderer R13: build failed before tests

R13 compiled the coherent `d3f71e4a607f5b11eae39903633780745a51bff4` source with the unchanged original native `d5279d963e2ae43d554956981fd7e484e19bdfe4` product. Build-for-testing exited 65 after 547.731815 seconds at 2026-12-02T02:56:08.851080Z. No test methods or Simulator invocations ran. This result does not qualify the complete framework or a structural runtime/UI path.

The concrete diagnostic is the compiler's expression-complexity failure at `ManagedAnyStructuralProjectionTests.swift:123`, in the 257-node depth fixture. The isolated source-only repair `c629be50c471258497f9f166a47d159beaf99486` expands the same fixture into explicitly typed statements. It preserves all nodes, ordering, parent IDs and assertions; product code is unchanged. The repair has not been compiled or executed.

The eight new structural projection/provider DATA methods remain pending. The previously accepted eleven original projection methods and the R5 original UIKit/native RTL journey retain their own exact-input receipts and are not replayed here. R12 Products and full R13 xcresult remain on the Mac. Google also retains the earlier sparse source-generation failure and successful materialization retry separately.

The shared Apple slot was handed back to OTZ-PRO03, followed by Hanlin. No follow-on compile or test was dispatched. `receipt.json` lists every closed packet input; `custody.json` records verified Google copies and the immutable source repair.
