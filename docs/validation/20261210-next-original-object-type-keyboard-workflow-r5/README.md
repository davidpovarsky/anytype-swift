# Original Object Type picker keyboard workflow R5

The existing Object Type result region now supports hardware-keyboard movement and activation. The original result order, renderer and selection/install routes are retained. This is an isolated source delivery; mounted keyboard and original App/Native acceptance remain pending.

## User behavior

| Input or transition | Result |
| --- | --- |
| Unmodified Down/Up while the result region has system focus | Move through available original rows in their existing order; clamp at the boundary |
| Return key-down on a focused result | Use the original canSelectType/didSelectType path |
| Repeated Return, key-up, modified commands, Tab or text/IME input | No new selection action |
| Search or presentation changes | Retire the local focus target; a retained callback cannot borrow the replacement rows |
| Creation cover, delete confirmation or an admitted write | Preserve the original lifetime and retire keyboard focus |
| Uncertain deletion outcome | Preserve the original same-instance uncertainty barrier |

Focus is never forced. A dashed inset identifies the local keyboard target while the original default-type indication and native row IDs remain unchanged. Distinct section occurrences get separate private scroll anchors. Ambiguous same-section duplicates receive no new keyboard target; the original touch UI remains unchanged.

## Source contract

The actual View adapter captures the rendered sections and reads the live focus binding. The original VM validates the complete ordered type/default witness, raw UTF-8 query and object/Space IDs, request, presentation and owner identity before accepting a key. A synchronous admission reservation rejects reentrant key callbacks. Activation consumes focus before the original selection callback; scrolling rechecks current input at its actual effect.

The shared SearchBar, existing callers, original service APIs, creation producer, coordinator construction and project configuration are unchanged. Installed read-only selection remains supported. Admitted writes are not cancelled or retried by this feature. Key consumption is not a native success receipt, and original local preference/Void callbacks do not become durable acknowledgements.

## Source fixtures and conservation

Two genuine App fixtures add 40 methods: 21 navigation cases and 19 selection/lifetime cases. They invoke the actual production View adapter and original VM, using the existing controlled original service/task fixtures. They cover ordering, boundaries, raw identity, stale rendered callbacks, focus loss, synchronous reentrancy, retained install/deletion work, actual creation-cover transitions and uncertainty retention. The fixtures record effects; they do not implement a second navigation or producer algorithm.

All 103 prior method bodies and assertions, all 33 original protected contracts and the two existing management fixture bodies are preserved. The register preserves its complete 229,698-byte prefix and adds one 3,134-byte owned entry. The synchronized AnytypeTests target is unchanged.

## Fixed source and acceptance

Source commit: 95f4fa58c9ea7b1fb6cc031f58e7c3749b80fa11  
Tree: 4c11ff6f8255b7616d5a66b6cd58f19fa58f2056  
Sole parent: dc83418676be082f4fb5732ab2d2c7909c1d6f15

Six complete public body readbacks and eight complete current canonical tree GETs match the frozen source. Eight qualified base vectors establish six exact changed leaves and preservation of every other subtree, including the existing R39 control/report documents. The immutable publication readback distinguishes this custody evidence from semantic and runtime acceptance.

All 40 new and 103 preserved App methods, Swift/Native compilation, mounted focus/scroll, IME, VoiceOver, Hebrew/RTL and iPad/iPhone acceptance are **NOT_RUN**. The task remains open. Original cross-session recovery limitations are retained; reopening the picker is not an authoritative recovery operation.
