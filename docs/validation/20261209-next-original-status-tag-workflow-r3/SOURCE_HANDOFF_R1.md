# Original Status and Tags workflow — source handoff

Source commit: `c77847b05c019a786e547ddb2aa3e21bae5360a9`  
Source tree: `410d5b1208bde3f9d087aca70975649adbe49e1f`  
Normal parent: `3c4e290d60d0805402ce32e484008fdadff0453e`  
Task: [1221359189976854](https://app.asana.com/0/1219604672449660/1221359189976854) — OPEN  
Source owner: agent-e6604d60d24c436c8a635beca4de9641

## Implemented behavior

The existing Anytype status/tag list and option settings consume the original selected-options model, search service and property services. Six existing Swift files are changed, with three new canonical AnytypeTests files. The UI uses its original rows, colours, property container, sheet and full-screen delete cover. No alternative editor, storage model, producer or SDK contract is introduced.

A parent or child mutation reserves this local workflow synchronously before its task starts. The task is retained and is never cancelled by reader retirement or presentation disappearance. The submitted object/Space/property context, original row or native option ID, draft text and converted color are captured. Before native entry, a retired context prevents the call. After entry, the original method is allowed to return; stale success cannot dismiss or update a replacement presentation. Successful single selection requests parent dismissal and immediately blocks another write until actual removal.

Create/edit uses the original service methods. Missing or empty create IDs and thrown errors remain unconfirmed; the draft is retained and no fabricated success ID is emitted. A real returned ID is retained even when the child has already retired, preventing another create in that same consumer. Multi-selection does not blindly toggle an already-selected returned ID off. A failure selecting a created ID cannot trigger another create.

Each real child has an exact UUID and captured settings configuration. The coordinator preserves its token while the sheet binding becomes nil. A create/delete continuation waits for the matching actual onDismiss, the admitted child's original method return, and the same parent being actually visible with a current original read. The parent's temporary disappearance under the full-screen delete cover does not manufacture a new presentation. Old callbacks cannot clear a replacement child. No timer or synthetic onAppear/onDismiss substitutes for real presentation events.

Search uses exact query/key/Space and independent presentation, query-revision and invocation guards. Old results, old errors and A/B/A searches cannot replace a current result. Loading, failure and genuine empty results are separate. The retry action repeats only the read. Original selected-ID publisher values reproject the retained native catalog, including readonly rows and multi-selection ordering. Only the owned Combine subscriber is retired; replacement awaits its owner cleanup and queued old deliveries carry the retired lease.

Deletion keeps each row until its original removal method succeeds. A confirmed multi-row deletion is serialized, stops after a failure or retired context, and preserves the remaining rows. The consumer does not manufacture rollback for a partially completed native operation.

## Producer boundary and unresolved acceptance

The original selected model publishes optimistic IDs before some native calls return. Its remove operation may partially succeed. The original create service may suppress an error into a nil ID. These producers and all 26 protected contracts are byte-exact.

After an uncertain mutation, the same workflow remains visibly unconfirmed and blocks further writes while reads remain available. Appearance, a new UUID, catalog search and optimistic publisher emission are not authoritative recovery. No unsafe toggle retry, duplicate creation, guessed rollback or title/color deduplication is offered. The independent producer-recovery proposal is not an implemented API used by this source.

The supplied consumer configuration is a snapshot. Original native authorization and cross-window writer ordering remain with their original owners. This implementation adds no fabricated account authority, document binding, SDK WriteOwner, CAS token or revision fence. CancellationError is not treated as native physical closure; retained tasks are never intentionally cancelled, and uncertain outcomes remain blocked.

## Evidence and acceptance status

| Evidence | Actual result |
|---|---|
| Whole authored source readback | 9 Swift bodies, 125,561 bytes, exact |
| Immutable Git source readback | 10 bodies including register, 282,538 bytes, exact |
| Canonical Git tree objects | All 26 changed-ancestry trees independently reconstructed |
| Allowed source change set | Exactly six original UI files, three new fixtures, one register append |
| Previous cumulative source ledger | All 158 bodies preserved; no overlap with these nine paths |
| Original protected contracts | All 26 fetched completely at actual parent and matched |
| Register | Entire 152,137-byte prefix retained; one 4,840-byte exception appended |
| New component fixture methods | 76: 24 parent, 22 search/subscription, 30 child/presentation |
| Swift compilation and App execution | NOT_RUN |
| Native transport, physical drain and durable writes | NOT_RUN |
| Mounted iPhone/iPad/RTL and keyboard flow | NOT_RUN |
| Reopened document and authoritative recovery | NOT_RUN / original producer contract still held |
| Independent semantic review | Pending separate owner review at this handoff |

The component fixtures suspend actual original protocol calls and supply explicit consumer lifecycle events. Their source is present in the unchanged canonical AnytypeTests synchronized target. Method counts, source integrity and component event scripts do not prove mounted timing or native acceptance. No old fixture or project/test configuration was weakened.

The source commit was published with a normal, lease-checked ref update and no force. The shared Root candidate was not changed. The source task and its original editor parent remain OPEN.

## Evidence files

- `COMPLETE_SOURCE_MANIFEST_R1.json`: exact original/postimage identities and source boundary.
- `COMPLETE_FORWARD_REVERSE_SOURCE_R1.json`: all changed text and complete forward/reverse reconstruction.
- `COMPLETE_APP76_METHOD_INVENTORY_R1.json`: all 76 methods and unchanged original target/exception blocks.
- `COMPLETE_ORIGINAL26_CONTRACT_BINDING_R1.json`: complete current original contract identities.
- `COMPLETE_SOURCE_PUBLIC_READBACK_R1.json`: complete pre-publication body/tree verification, including its historical pending-ref label.
- `ACTUAL_SOURCE_PUBLICATION_R1.json`: subsequent successful actual branch GET and normal publication.
