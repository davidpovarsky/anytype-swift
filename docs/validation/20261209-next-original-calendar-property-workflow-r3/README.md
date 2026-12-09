# Original Date property calendar — consumer source delivery R3

Source commit: **312121a67d657d83a0649fe253b69f634dde0ed2**  
Source tree: **865aeaa1ececb0feef7c9f325b021f8f6d5e2e6b**  
Normal parent: **3c4e290d60d0805402ce32e484008fdadff0453e**  
Original Editor child: **1221363436529727 — OPEN**  
Author: **agent-e6604d60d24c436c8a635beca4de9641**  
Run: **chat-5ffd8605bd054ec092acbe84f5f2d7b9**  
Conversation: **conv-255b921ab603498188a57fe1ea49dfdb**

This delivery changes the four existing original Date-property Calendar consumers and adds two genuine fixtures in the existing AnytypeTests target. The actual parent remains PropertyValueCoordinatorViewModel.dateModule. The original CalendarView, DateCoordinatorView, services, data cache and native invocation are unchanged. The original constructors remain valid, including a standalone calendar with no coordinator.

## Product behavior

A selection or clear reserves one write before its first suspension. The model captures the original object ID, Space, property key, editability, parent identity and exact date payload. Its retained, uncancelled Task uses the original PropertiesService. It inherits the original task-local dispatch context. Dismissal does not cancel the awaiting caller, and no detached task or timeout pretends that native work drained.

The selected-day payload still uses the original trimTime() followed by timeIntervalSince1970. Clear still writes the original numeric zero. Ordinary selection keeps the calendar open. Clear requests dismissal only after the original async service returns successfully and the exact parent remains visible, uncovered and current. An old completion cannot dismiss a replacement parent.

The incoming optional value, displayed draft and last completed service request are separate state. The default date for an empty property is a browsing cursor, not proof of a stored value. A thrown mutation retains the draft, exposes an explicitly unconfirmed result and blocks further writes in the same workflow. An original child visit or reappearance cannot remove that barrier. There is no automatic replay, speculative rollback or claim that reopening obtains an authoritative snapshot. A new persisted recovery contract is outside these four consumers.

The analytics metadata lookup remains after the original service return. Its failure cannot reclassify that completed call as a write failure. The delivery does not equate service completion with a disk flush, remote sync, cold reopen or durable-save acknowledgement.

The allocated View renders the same original CalendarView. Its private @State is deliberately realigned by reconstructing that original component after a denied current callback. Each real callback also captures the calendar instance identity, so a queued callback from an old component cannot begin a write after the prior request finishes.

## Original parent and date-child lifetime

The coordinator still creates the original EditorDateObject with the exact selected Date and Space, then presents the original DateCoordinatorView. Only one child is admitted at a time. Its actual UUID remains held after the sheet item binding becomes nil. The expected-ID binding and actual matching onDismiss callback govern release; a request to close, content disappearance, old binding or wrong dismissal ID does not release a replacement.

If the system actually hides the parent, its real same-parent onAppear is required before further actions. If the parent remains mounted beneath the system sheet, it stays visible but blocked by the cover until actual dismissal. The consumer never invents an extra appearance event or native refresh.

Readonly date browsing remains available without edit permission. Mutation still requires the original isEditable input and nonempty original identity. An object, Space, property-key or editability replacement retires the old consumer. No account generation, native Owner, editor Binding, CAS or authoritative provider is invented. The original DateCoordinator providers retain their separate behavior and acceptance requirements.

Operational pending and unconfirmed messages include Hebrew and English. Original labels, user metadata, calendar localization and text styles remain in use. Actual Hebrew/RTL and mounted layout behavior still requires device or simulator execution.

## Source custody

The four preimages match official anyproto/anytype-swift develop at 7f4faf14b1d14274564a182c223d408527ce028f. Root's exact six-file positive allocation is identified by SHA256 341ad0ffcec21dfea59339b85df627ebe8aab779b8823b0fb13e894df2d18365.

The existing 152,137-byte upstream-exception register prefix is exact, followed by this lane's 4,049-byte appendix. No prior exception is rewritten. All 158 previously delivered source identities are preserved through the immutable base and exact seven-leaf canonical tree difference. All 30 protected contracts and the additional original PropertyDetailsStorageProtocol are unchanged. No SDK, provider, model producer, project, test-plan or existing fixture is changed.

The whole forward/reverse delta includes every old and new source byte, both new fixtures, and the complete register prefix. Canonical Git-tree and full immutable body readbacks are separate from semantic review or execution. Private owner/inbox/HB and allocation packets are kept out of this public subtree.

## Genuine fixtures and remaining gates

The two new classes contain **54 actual test methods**: 30 operation cases and 24 presentation cases. They instantiate the actual Calendar ViewModel and coordinator. A controllable implementation of the existing PropertiesServiceProtocol suspends the actual awaited request and records its exact payload, call count, active requests and cancellation at return. Fixtures await the retained production Task.value and check zero active/pending work before emergency cleanup. Cleanup is not counted as successful drain.

Cases cover selection/clear overlap, failure and cancellation-shaped failure, metadata failure after native success, parent replacement, original date and zero payloads, readonly navigation, current versus stale calendar callbacks, actual expected-ID sheet binding, both parent-return/dismissal orders, uncertainty across child visits and stale callbacks against replacement children. The unchanged synchronized AnytypeTests group includes both new root fixtures; its membership exceptions do not exclude them.

**Execution status: all 54 App methods NOT_RUN.** Swift compilation, Native, mounted sheets/calendar, Hebrew/RTL, keyboard, iPad/iPhone and persistence/reopen are also NOT_RUN in this GCP-only source delivery. No translated model, fake completion shortcut, alternate calendar, producer rewrite or lowered acceptance gate is introduced. The original native operator and product acceptance owners retain those gates.
