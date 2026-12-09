# Document link occurrences — source implementation

This change adds a destination-focused review to the original Sidebar's Links facet. It keeps every original outgoing link occurrence, including repeated links to the same object and links whose target is empty, unavailable, archived or deleted.

The review covers links loaded in the current document. It is not a backlinks index or a global document search. The existing flat list remains available with its original scroll state, Reveal/Open actions, keyboard navigation and VoiceOver rotor.

## Behavior

Destinations appear in the order of their first original occurrence. Nonempty targets are grouped by their exact UTF-8 object IDs; title, case, whitespace and Unicode normalization do not supply identity. Empty targets remain separate because they have no qualified destination. Each group preserves the original order and state of every occurrence.

Selecting a destination chooses its first occurrence. Previous, Next and the occurrence list change the selection without wrapping or filtering unavailable rows. Reveal and Open are separate explicit actions. Reveal invokes the original Sidebar navigation; Open prepares the unchanged PinkhaNativeLinkedDocument.Request and uses the original host's existing handoff. Archived targets follow the original openability rule. Empty, unavailable and deleted targets keep source Reveal but do not gain a target Open action.

The new view uses the original sidebar keyboard-row modifier and rotor, localized Hebrew/English labels, leading alignment and semantic forward/backward icons. It adds no preference, document subscription, provider, router or storage.

## Original authority and stale actions

One original PinkhaNativeBlockNavigation.Context remains attached to the review. It validates the actual native document, account, window, write owner and presentation. The Core context additionally binds the original account/window input, Space/object IDs and this Sidebar instance's session/generation.

The complete ordered original link snapshot is part of every review witness. On each explicit action the same retained Core value consumes the displayed revision before the synchronous Context/current-source read. The native consumer rereads the original traversal and original SidebarItems projection, including all target labels/states. A change to any occurrence or scope invalidates the review.

A callback from an old selection or replaced review cannot retire its replacement or cause another original read. Rebuild, invalidation, page/facet departure and Sidebar dismissal retire the review. Final checks and original navigation/request preparation have no intervening await. The unchanged Request retains its original dismissal-time/native-route checks; this change does not claim to mount or replace that route.

Projection and currentness comparison are linear in the loaded snapshot. Grouping runs once when the review is created. A complete original reread happens only for explicit actions, never once per rendered row. There is no recursion or silent row cap.

## Scope and ancestry

The source is an isolated normal descendant of HeadingDestination80dcc7332da3e0a46621df15c7461364b70e50e2. Exactly four new product/test files and the existing Sidebar change. The ten substitutions in sidebar-original-inverse-r1.json reconstruct the entire original106967-byte Sidebar exactly. All prior HeadingDestination source/tests and its frozen validation controls remain inherited unchanged.

Task:1221232605742711, parent Sidebar1220172423938123. Root source grant883915e0 and full ownership unionc7f425 are retained alongside the implementation. The allocation is the same combined Research64MiB disk/256MiB RAM source envelope; it is not a build allocation.

## Validation status

Ten Core fixtures cover original order and repeated destinations, all unavailable states, opaque UTF-8 identity, original row ambiguity, no-wrap/no-skip selection, complete unselected payload changes, all scope/session/generation changes, stale and duplicate actions, failed original reads and all8192 loaded occurrences.

Six App fixtures use the genuine original BlockInformation, BlockLink, SidebarItems, LinkedDocument.Selection, ObjectDetails/BlockLinkState and keyboard-navigation values. They check the lossless converter, original state/openability, the selected repeated block and original collection route, current native snapshot changes, byte-exact metadata and original occurrence keyboard order.

No compiler, Core test, App grammar, App fixture, mounted UI, reader, permission, save/ACK/Undo or device test has run for this source. Source hashes, whole-file inverses and scoped publication are mechanical source evidence only. Native validation requires a separately allocated finite original-package phase. Broad Sidebar/App acceptance remains open.
