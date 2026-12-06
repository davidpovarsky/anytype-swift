# Original Quick Capture move preservation — source handoff

Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Agent: agent-3f0aa566e5f5467cb3a39b8f30884658
Run: chat-f5a7a372d31b4181a25a185af4a8ccc8
Asana: 1221197134070804
Original IDEA08: 1219855647918119

## Requirement and defect

The original moveDraft authorizes deletion of the source after a projection matches
text strings and content-type counts. That comparison can accept missing marks,
colors, check state, fields, links, assets, order and hierarchy. The original
BlockInformationConverter also omits native fields such as file hash, vertical
alignment, restrictions and unknown protobuf data.

Baseline commit ac6c6c97eeaa21ed4023bbc8c2daa0c127478120 preserves the unchanged
product source and fifteen genuine App fixtures: thirteen expected loss refusals
and two preservation controls. This is a source baseline, not an executed failing
native test. Its actual runtime status is NOT_RUN.

## Product change

The original content type now retains the full original ObjectShow block records
and complete object details, in addition to the existing editor projection. It
compares original protobuf bytes with deterministic field ordering in this process
and schema. This is not a new storage format or a persistent canonical hash.

An iterative ordered graph comparison proves all native fields and child edges.
Only the fresh block identities, their corresponding graph edges and proven internal
link rebinding may differ. Shared table cells are represented once. Duplicate IDs,
cycles, missing children and disconnected records refuse deletion. IDs and all
text use exact UTF-8 identity. Opaque unknown/reference-bearing content and
unproved remapped assets conservatively retain the source. Actual native file
hash, completion and metadata must survive.

Original user properties must survive; creation/index bookkeeping is explicitly
excluded. The sole empty paste-focus block can be ignored only by its exact ID and
only while it remains completely empty. Styled, marked or unknown data in that
block cannot disappear.

The original service copies empty rich blocks, requires the original cross-space
type mapping, reads back the complete destination, rereads the source with its
original IDs and payload, then rereads the destination before deletion. Any
inconclusive read or mismatch uses the existing failure path. Both draft pointers
remain available throughout copying. The reviewed exact atomic pointer
acknowledgement is retained.

## Fixtures and current qualification

The fifteen original helper fixture bodies are retained; fifteen additional
native-model fixtures cover raw fields, immutable asset data, unknown fields,
tables, local links, metadata references, properties, the exact paste placeholder,
malformed graphs, source identity and a 2,048-deep hierarchy. The only harness
adaptation is a conditional import for the explicitly named
OriginalQuickCaptureMoveValidation module. It must compile the actual product
source, never a copied predicate or substitute models.

Nine additional methods in the existing original QuickCaptureServiceTests exercise
the actual service through its original protocol unit-test boundaries: complete
move, lost formatting, changed source, changed destination after source read,
failed readback, failed deletion, missing type mapping, cancellation after paste,
and wrong destination type/Space. All fifteen prior method bodies and assertions
remain. These controlled service RPC fixtures do not qualify a live middleware
clone or actual devices.

Four Swift grammar checks completed at 2026-12-06T02:02:13Z with exit 0 and all
source hashes unchanged. Exact commands and hashes are in source-grammar.json.
Grammar does not check imports, model/API type compatibility or runtime behavior.

- Helper 30 native methods: NOT_RUN at this source freeze.
- Original App service workflow, compilation and runtime: NOT_RUN.
- Original live engine clone, iPhone/iPad, UI and cross-device behavior: NOT_RUN.
- Original SDK producer remains under its existing owner. No producer, Lib,
  protobuf/model or dependency manifest was replaced.

## Remaining boundary

The final source/target reads reduce the observed asynchronous race; they are not
an engine transaction or cross-client compare-and-delete. A later remote edit
still requires a native transactional capability to eliminate that interval.
Unknown equivalence retains recoverable originals, and no successful text-only
copy is treated as proof. App lifecycle, inbound references elsewhere in the
workspace and other Quick Capture workflows are not qualified by this handoff.
