# Original citation occurrence selection

## Product change

The existing document citation review can now copy an explicitly selected group of occurrences in one operation. The original “Copy all” and per-row copy actions remain available.

The Core target adds `rows([Int])`. Values are original association-array ordinals inside the captured Review UUID. They are not canonical reference IDs. Duplicate, unknown and non-reference ordinals are rejected; an empty selection cannot produce copy text. The output follows the original review order regardless of the order in which the user selected rows. Repeated references, locations and editions remain separate occurrences.

The original native List adds selection toggles, a selected count, Select all, Clear selection and Copy selected. Selection is scoped to the current Review UUID. Its getter refuses a retired review even before the View change callback clears the stored set. Selection actions also check the current review and busy state. A new read, reformat or retirement changes/removes the review and clears the visible selection.

The selected target only chooses the output labels. The original complete Input witness still covers every returned record, including unselected references, other association kinds, original order, raw Unicode, unknown shadow fields and exact date bits. Copy follows the original authorized reread, full witness comparison, final native-owner validation and synchronous PasteboardHelper call. No await has been added between the final comparison/owner check and that call.

The original formatter continues to provide every label. This feature does not persist a document or application format preference.

## Exact source scope

- `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/Research/PinkhaResearchCitationReview.swift`
- `Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchCitationReviewView.swift`
- New `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/Research/PinkhaResearchCitationSelectionTests.swift`

Product commit: `4b285c6ab6f81fa56d498a0883a976d8c68930e9`, direct child of qualified `83eac610282470663ef9ae493070ee4576f07d49`. Tree: `136dc91c55e9a411f1602410842320f4a74994d0`. The exact comparison contains only these three files.

The complete inverse records three Core replacements and five View insertions. All original View read/copy/reformat/retire/error functions are preserved in the exact 5,253-byte suffix, SHA256 `64f3f9b992f3301705f098a885dfd02687b23f20a4bf8296be30a8e60d42775d`. The original Input witness, beginCopy and copyText bodies are byte-exact. WorkspaceModel, WorkspaceView, formatter, provider, store, SDK and existing acceptance controls are untouched.

## Genuine fixtures and acceptance boundary

The original ten `PinkhaResearchCitationReviewTests` methods remain byte-exact: 18,135 bytes, SHA256 `c4009dbf8a80a65ec543081da11ad68d23982a00e35ff4fcee4977e3c6e0d00a`.

The new ten methods exercise the actual existing records and Presentation state:

1. Original occurrence order despite reverse tap order and non-reference ordinal gaps.
2. Repeated IDs, document/block/semantic locations, malformed retained anchors and separate editions.
3. Empty, duplicate, negative, out-of-range and non-reference selection refusal.
4. Every original formatter style and Hebrew/English locale with exact Unicode/bidi bytes.
5. Full-copy invalidation when an unselected reference or other-kind record changes.
6. Every hidden public field, unknown shadow fields, raw Unicode equivalence and exact date bits.
7. Review, scope, locale, style and generation binding.
8. Failure, cancellation and single-use completion feedback.
9. Legacy all/one parity and selection that leaves an unchanged blank label unselected.
10. A bounded 4,096-record group with 3,510 reference occurrences and 206 selected occurrences, retaining the full hidden witness.

These are candidate-only tests for the new API. No historical baseline compilation or execution is asserted. The large fixture establishes intended finite correctness coverage; it is not a performance measurement.

**Core20, Swift compilation, App grammar/typecheck, mounted UI, native clipboard readback, RTL/VoiceOver interaction, device and performance acceptance are NOT_RUN.** Source publication and byte verification do not qualify those gates or close IDEA04.

## Positive ownership and retained uncertainty

Task: `1221284926108915`, under IDEA04 `1219855647918183`. Owner: agent `30674a23edc04dc3b3771c6d255c64dd`, run `b7578f4c020e43849da5337f9fd906ab`.

The original identifier `1221228953033234` is a live Asana story/comment, not a task. Its complete positive allocation matches the original Git claim at `09f11b69f32a94e252447654ef7098dfad8093e3` and identifies this same agent/run. The earlier wrong task lookup remains recorded as Unrecognized; it is not an ownership release.

The one original bounded three-host observation `job_8a38cf45ef81` ended exit0 in 60.49 seconds. All 2,228 original command groups and three original transports plus the GCP controller/group closed. There were no dirty exact-scope paths, no status/index error with materialized scope, and no UNKNOWN row containing a materialized scope file.

Historical missing, broken and bare roots and the bounded discovery limits remain UNKNOWN and held. The initial broad report included unrelated unresolved tree metadata rows in a field whose name was too broad; the versioned positive-owner summary preserves that diagnostic and distinguishes those rows from actual scope conflicts. No runtime guard was changed and no read was repeated. Remote reader self-absence was not separately observed.

## Evidence classification

Full source, the complete source inverse/diff, own claim, safe ownership summary and exact source readback are public. Full Asana/HB/inbox, original ownership controls containing foreign registration history, and raw host ownership responses remain private on GCP. Public files reference their exact private paths and hashes without embedding the foreign bodies.

Current Research allocation is Mac source 64 MiB disk / 256 MiB RAM and separate GCP source 256 MiB / 512 MiB. This source delivery allocates no Native execution and releases no physical bytes, historical source or foreign ownership.
