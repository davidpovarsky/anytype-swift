# Original table subscription lifetime

Task: 1221276204164635, under original UI master 1221014094580415.

## Product change

SimpleTableBlockView.update(with:) now cancels its previous editing-state, selected-cell and menu subscriptions before replacing the previous table owner. It still constructs the real original dependencies and performs every original layout/data-source/width step. The entire product change is one cancellables.removeAll() insertion. All four other original methods are byte-identical.

The shared base is 83eac610282470663ef9ae493070ee4576f07d49. The original view is also byte-identical to official upstream 7f4faf14b1d14274564a182c223d408527ce028f. The preimage and exact inverse are retained. No existing shared branch or original worktree is edited.

## Five original App fixtures

The same fixture is used in baseline and candidate. It mounts the real SimpleTableBlockView, uses the original EditorRouter, SimpleTableDependenciesBuilder, SimpleTableStateManager, ComputedTable, collection data source and layout, and exercises actual published state and selected cells.

The cases cover previous-owner editing/lock emissions, previous-owner selection/menu emissions, same-table reconfiguration, repeated A/B/A ownership, and unchanged current-owner row/column/cell behavior. Hebrew, English and emoji table models remain unchanged. Original MockBaseDocument and BlockActionHandlerMock are reused as fixture inputs; no original SDK or renderer is replaced. The small accessory input is inert and no text-edit action is dispatched.

A previous real state manager is explicitly retained to deliver a deterministic owner-transition event. This does not claim that every application route retains such an owner. The five cases have **NOT_RUN**; no baseline failure, candidate pass, runtime memory improvement, screenshot or device result is inferred from source review.

The fixture uses the existing AnytypeTests synchronized group and original Anytype.app/Anytype TEST_HOST. Project file remains 166737 B / 16ea0510d7e29e5b35cb603e668d76697ae084ad0579e54828fc86a9d5ccdad6. No alternate target, host, SDK stub or build wrapper is introduced. Original App acceptance still requires the current App owner's qualified SDK/CSQLite route and a separate resource allocation.

## Original-source authority and ownership

The user expressly requested original UIKit/editor fixes and completion. Root authorized the exact bounded ownership observation and direct isolated implementation after a clean result. This is the narrow, documented original-source exception for these two files; no global source registry is modified.

Fresh Asana/Git/HB and original GCP/Mac1/Mac2 worktree reads found no exact competing dirty path or fixture in all 1,116 observed registrations. All 2,475 observed child process groups and both SSH transports closed. Unknown/missing registrations and bounded discovery truncation remain UNKNOWN and protected. The read is not an owner release. Engine and Research separately confirmed their own non-overlap.

Original table-text persistence, native table reveal, table export, PDF colors, Writer f87, Properties, SDK/App and other producer scopes remain held and unchanged.

Current allocation is source160 MiB disk/256 MiB RAM; Native0. Publication is an isolated normal descendant with no force push. Parent UI, whole-App, device and TestFlight gates remain open.

## Evidence

- complete-original-source-and-fixture-inverse-r1.json: full forward/inverse and complete original input identities.
- original-product.patch: the one production insertion.
- Same complete fixture bytes in baseline and candidate: 14502 B / a157193b510bd088e830582dfacabecf8603177f1d392a6f248395ecca87eb7e.
- Native/App execution: NOT_RUN.
