# Original selected-block questions — source handoff R2

## Status and immutable source

The original selected-block question consumer is implemented in source commit `792a0c9dc009073111605d948b0803de03133662`, tree `79e647e80557bdd95b1a9b5774277daf99e3f11d`. Its sole parent is source R1 `b4e03ee1acdedf9152c054a9ef6ccd9ad3e12692`, whose sole parent is the accepted Root source `74b8b6408cb16acb4217342b1e325fb5e5a75323`.

Branch: `codex/chatgpt-wave15-next-block-question-entry-20261209-r3`.
Execution task: [1221309077902122](https://app.asana.com/0/1219604672449660/1221309077902122).
IDEA03 parent: [1219878944126260](https://app.asana.com/0/1219604672449660/1219878944126260).
Both remain **OPEN**. This handoff qualifies source implementation and exact publication. It does not qualify compilation, runtime, a device build, or product acceptance.

The source comprises five production files and two canonical fixture files, seven complete bodies / 152,077 bytes. The prior tracked handoff set of 115 bodies / 1,909,784 bytes is unchanged. The resulting tracked source-and-fixture handoff set is 122 bodies / 2,061,861 bytes. This is a tracked delivery inventory, not a count of every file in the repository.

## Product behavior implemented

The stock original editor block menu offers question access for one qualifying selected block. Admission captures the original block, object, space, owner, source binding, traversal path, native payload and presentation context. The action is consumed once. A changed menu generation, changed selection, changed payload, stale document/source binding, moved or deleted block, covered presentation, missing original owner, or unsupported managed/prepared route cannot silently retarget the action.

The new block-scoped question list uses the original authoring controller and its unchanged research-model supplier. It projects original repository questions onto the exact selected block, retains the original question DTOs and repository order, and separates open and resolved questions. Create, review, edit, resolve, reopen and removal route through the existing original question editor and review view. No repository, writer, serialization, provider, storage index, SDK implementation or alternate editor is introduced.

A current question snapshot is required for every action. Review/edit additionally obtain a fresh original question read and compare the complete expected question witness. Deleted, rebound, foreign, duplicate or changed payloads are rejected. Returning to the block uses the original controller's native navigation.

Hebrew and English presentation text, inherited RTL, original theme colors, Dynamic Type and accessibility identifiers are implemented. A lightweight observation of the existing original document publisher coalesces updates; no new polling service or persistent cache is added. Exact native context validation remains part of action authorization.

## R2 original lifecycle completion

R2 changes only the new consumer view/session production file. The other six source-and-fixture bodies, including all 42 fixture functions, are byte-exact to R1.

The matching actual child-dismiss callback and session/host retirement now invoke the original controller's `presentationDidDisappear()`. Explicit user Close invokes the original `cancelPendingNavigation()` before retirement. The original navigation controller and its intentional `dismissalHandoffGeneration` exception are unchanged.

The new host observes the same original controller and displays `controller.message`, including original missing or ambiguous anchor diagnostics. It continues to display its own session error independently. No replacement navigation state or test-only runtime hook was added. This closes source wiring gaps identified by Root's source review; it does not assert an observed stale native reveal.

## Exact source inventory

| Path | UTF-8 bytes | Git blob |
| --- | ---: | --- |
| `Anytype/Sources/PresentationLayer/TextEditor/EditorPage/EditorPageBlocksStateManager.swift` | 30,862 | `cd29ce67e92e4885a7f1c8910c95e76b5fcdc376` |
| `Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift` | 49,737 | `706f0b2404dd0c3a36aabcc8425e3a1ce0f97f7a` |
| `Anytype/Sources/Pinkha/Authoring/Navigation/PinkhaNativeBlockQuestions.swift` | 15,498 | `b28df629cf1cb927e2a6aa5f673f343f4bdfa831` |
| `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchBlockQuestionsView.swift` | 19,226 | `14b0b8c0d118309cc0b1d9a734abe99ea1dc8b01` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchBlockQuestions.swift` | 4,759 | `3962d423f9e54136727f7e9f0a90cf53f1328f59` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchBlockQuestionsTests.swift` | 13,664 | `92212ef920a10b62c329f4c4539da067d9697cd8` |
| `AnytypeTests/Pinkha/Authoring/PinkhaNativeBlockQuestionsTests.swift` | 18,331 | `d4cb756870ec1b5fd53796816b8ee6a42d410ec7` |

The complete SHA-256 inventory, additive preimage/inverse proofs and preserved handoff inventory are in the accompanying JSON evidence.

## Source validation actually completed

- Full permitted additive differences and whole-file inverse verification for the two pre-existing files.
- Exact unchanged original authorization, research-model supplier, sidebar factory and original block-menu handler regions.
- Exact original controller lifecycle calls in the new view, full inverse to its published R1 body, and unchanged original navigation methods/handoff exception.
- Full public UTF-8 body reads of every cumulative source/evidence change at immutable source R2: 15 bodies / 228,278 bytes.
- Canonical Git object verification of 84 complete public tree objects; all changed and prior tracked paths resolved against the immutable R2 root.
- All prior 115 tracked source/fixture bodies preserved by exact blob identity and original byte/SHA-256 ledger.
- Normal parent ancestry and branch compare-and-update; no force update, producer-branch mutation, or Root-branch mutation.

See [publication-readback-r2.json](publication-readback-r2.json), whose exact source receipt is 5,628 bytes with SHA-256 `2f2099a394bb48fdacdea3fd0cad415583683a862c0cba18f69a2bef5fa9e721`. Its private full body/tree custody archive is 881,263 bytes with SHA-256 `f826a62d9620fe427a28f2d048f1d918b9bda0b3913a7b501e05d8fa9127af79`.

The receipt records source-only GCP work within the granted 128 MiB disk / 128 MiB RAM envelope: all seven owned namespaces 45,636,308 bytes, verifier peak RSS 30,015,488 bytes, verifier address-space cap 100,663,296 bytes. No Mac or native process was allocated.

## Fixture and acceptance status

| Gate | Status | Scope |
| --- | --- | --- |
| Core fixture source | 20 cases written; **NOT_RUN** | Exact UTF-8 block scope, original read validation/order, duplicate/foreign identities, complete question payload witness, stale selection, long original question sets |
| App fixture source | 22 cases written; **NOT_RUN** | Actual App block/converter/traversal values, one-shot native menu admission, payload/path mutation, edit guard, production read/dismiss token state, original expected question values |
| Swift grammar / compilation | **NOT_RUN** | No Swift tool or compiler command in this source-only allocation |
| Original mounted editor/controller acceptance | **NOT_RUN** | Real owner/source binding, selection and presentation lifetime, native navigation and cancellation |
| iPad / iPhone product acceptance | **NOT_RUN** | Hebrew/RTL, keyboard, Dynamic Type, VoiceOver, read-only/managed behavior and long documents |
| Distribution / TestFlight | **NOT_RUN** | No acceptance or release claim follows from this handoff |

The 42 fixtures are meaningful source additions to canonical existing test directories. They do not simulate a native owner, provide a fake provider, or count as executed acceptance. Existing project, test configuration, dependencies, SDK and earlier fixture files are unchanged.

For a separately allocated original native acceptance owner, important scenarios are: selecting one actual block then creating/reviewing/editing a question through the existing editor; editing or replacing the block before activating its menu; moving/deleting the block while its question list or child editor is open; switching/dismissing the document; closing during pending anchor navigation; child dismissal with the intentional original navigation handoff; missing/ambiguous anchor feedback; ordinary read-only and managed routes; repeated and old child callbacks; and Hebrew/RTL on iPad and iPhone. Preserve the original repository and document writer in every scenario.

## Held original boundaries

All five original Coordinator producer scopes, original question editor/review, repository/write owner, native source binding, original navigation implementation, SDK, renderers, project/test configuration and prior fixtures remain held and unchanged.

The restrained inline question indicator belongs to the existing original native renderer/decoration owners and is **not completed by this consumer**. Managed/prepared host routes require original owner qualification and remain excluded. Neither this handoff nor the current source tests release those original owners or satisfy the full IDEA03 acceptance task.

The final evidence commit may be a normal documentation-only child of source R2. Its own immutable leaf is recorded after publication in the delivery receipt rather than self-referenced from this document.
