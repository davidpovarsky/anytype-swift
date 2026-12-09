# Search and location filters for document comparison

The original document-reference chooser now offers local text search, a location menu, visible/total counts, a clear action and an explicit empty state. It keeps the first and second selected occurrences in a separate summary, including their original record positions, locations and recorded editions. A selected occurrence hidden by the current filters is labeled as hidden and remains selected.

## Original records and authority

Filtering returns the original Review rows in their original order. It does not create another Input, regenerate carrier UUIDs, deduplicate association IDs or normalize source identity. Distinct duplicate occurrences and Unicode-distinct recorded editions remain separate. Invalid reference/location rows remain visible when their presentation fields match, and the unchanged selection guard still refuses them.

Whitespace-separated query terms use AND semantics across the displayed localized formatter label, provider ID, canonical reference, original block ID and verified recorded edition ID. Matching is case/diacritic insensitive under the supplied locale. The original formatter and stored bytes remain unchanged. Provider payload and unknown fields are not search fields, but remain in the complete action witness.

Location choices are All, Document, Block, Text passage and Invalid location. Query/location changes affect only the list. Changing the original Review ID clears the local filters. Full original totals and the distinct chosen-pair summary remain available even for an empty filtered list.

## Unchanged original flow

The original Pair, requests and entire Presentation state are byte-identical. The complete original App session is byte-identical, including all authorized reads, generation/cancellation fences, fresh full-input comparison, actual sheet dismissal, current presenter gate and final original reader route. The original Choice, Location and Error helpers are also unchanged. The existing native SwiftUI List renders the filtered occurrences using their original ordinal IDs.

WorkspaceModel/View, SourceComparisonView/Pane, provider/repository, formatter, SDK, pins, stores and physical evidence are outside this edit. The source still mounts the same original comparison renderer only after the original complete authorized reread succeeds.

## Verification and limits

The new genuine XCTest class has ten methods covering empty queries, AND matching, localized/custom labels, Unicode, all location facets, invalid metadata, duplicate and distinct-edition occurrences, hidden choices, full hidden-record witnesses, stale scope/cancellation and 4,096 original occurrences. All eleven prior method bodies are unchanged. The intended component cohort is 21 methods.

Whole-file forward and reverse operations restore the exact original Core and View. The source contract proof independently records the unchanged large regions and original fixture bytes. The original historical Core11 PASS is preserved as historical evidence. The new Core21, Swift/App typecheck, mounted UI, RTL/VoiceOver/device and performance acceptance are NOT_RUN. No new compiler, Native, provider fetch or timing measurement has run.

## Ownership and evidence

Task1221292169917622 continues the positive original IDEA09 story1221201625414255 under the same Research owner30674/b757. The shared83eac source and original Core/View blobs were freshly verified before claim. One original bounded ownership audit a0d952 completed with zero scoped dirty files; all2,240 observed command groups and original GCP transports/controller closed. Unknown roots, discovery limits and every physical owner remain protected.

All raw ownership, heartbeat, inbox and foreign registry data remain private. This public source delivery contains only product code, own source contracts and safe proof/hash references.
