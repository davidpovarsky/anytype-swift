# Original heading and native subtree move

Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Agent: agent-30674a23edc04dc3b3771c6d255c64dd
Claim: 1221200592453619; implementation update 1221201013221372
Allocated base: 685f49c6d0d0c87130f16296e93358968f9fdbea
Branch: codex/chatgpt-wave15-next-heading-move-20261206

## Product behavior

The existing outline heading menu offers an explicit review action for moving one ordinary H1–H4 heading and its actual native descendant blocks before its previous native sibling or after its next native sibling. The target can be a paragraph absent from the filtered heading outline. Existing original native child order supplies both targets. The action does not collect subsequent flat sibling paragraphs into an invented section. Toggle headings keep their original behavior.

The existing one-per-rebuild native traversal stays unchanged. The menu builder performs only an in-memory single-block eligibility read. Only its explicit Button action reads a fresh native traversal and materializes the selected heading's path, subtree and eligible neighbors. The stored review appears inside the existing Sidebar with actual title, nested-block count, direction buttons and Cancel; there is no new modal/host/Coordinator. A review UUID plus the native rebuild generation fences each action. Rebuild, page/facet/query change and disappearance retire the review; a stale button cannot affect its replacement. Original BlockInformation values remain retained alongside a temporary deterministic original protobuf witness, including exact native IDs/ordered children, opaque marks and fields, background and configuration metadata. SwiftProtobuf at original pinned c6fe6442e6a64250495669325044052e113e990c3 supplies deterministic map ordering; this is not a persisted canonical encoding. Unsupported original converter cases are refused before invoking their assertion path.

Every action checks the retained original Context, current document/window/owner/permissions, current rebuild generation and freshly read full native values. It then synchronously captures the original single-block rich move before creating a Task and passes that Task to original tracking. The original native retained-input/owner/save/Undo implementation is unchanged. Visible order only changes through actual native publication; admission does not assert success. No automatic retry follows an uncertain result.

## Scope and ownership

Only the five allocated source/test paths in ownership-scope.json and this delivery directory are changed. The existing editor, captured producer, handler, receiver, repository, SDK, converter, native traversal and pins remain original. All missing/bare/unreadable/discovery-limited host registrations remain UNKNOWN. The known Cherri device reservation remains owned/UNKNOWN, not a zero-budget or released claim.

Original contracts inspected: Context b75dbecc; traversal4872b09f; HeadingStyle d2aee0ab; captured handler6f0a2f75; managed input63fd8293; managed document12e48870; receiver8693bf45; BlockInformation ac2af744; original converter a122f201; BlocksModelsConverter31614cc5; configuration metadataf7bd5b05; SwiftProtobuf BinaryEncodingOptions e766150a. No source modifications to these paths.

## Qualification at source publication

Core ten methods are meaningful intent/projection tests: actual native neighbor ordering, boundary refusal, full snapshot/generation/hierarchy changes, raw Unicode/scope/configuration, descendant/neighbor payload changes, malformed/ambiguous trees, immutable capture/repeated action refusal, reparenting and 4,096 nested blocks.

Six genuine App source methods use original Services/SwiftProtobuf/BlockInformation/traversal/converter values. They cover original H1–H4, native nested scope and paragraph targets, unknown marks, deterministic map ordering/raw Unicode, omitted configuration metadata, generation retirement, unsupported cases and original hierarchy ambiguity. The filesystem-synchronized original AnytypeTests group discovers its Pinkha folder; source presence is not execution.

At this publication: Core native NOT_RUN; App grammar NOT_RUN; App typecheck, mounted original capture/permission/ACK/Undo, device and full product NOT_RUN. Native has no allocation in this source-only phase. Reviews and eventual source-bound native results will be separate receipts.

## Source admission and custody

Fresh source-only worktree creation completed 2026-12-06T15:25:48.834049Z under actual host policy5732d515. Source budget64MiB disk/128MiB RAM. Original ownership record43f4d6a2 and all three physical inventories remain immutable; allocation approval is separate in claim.json. No shared cache, simulator, original producer or foreign process changed.

## Pre-native review correction

Source b7b258 was reviewed but never dispatched. Root correctly noted that SwiftUI contextMenu evaluation is not a documented selected-row-only guarantee. The successor moves expensive projection to one explicit menu action and stores only that selected review; Core10, native adapter and six App source fixtures remain byte-identical. The initially frozen b7 runner/spec/source-read are preserved as unrun preparation. Current qualified root3b699f36afd6cc053b736238c4926a8191b66b7a is normally merged before final source freeze; no earlier PDF source is restored.

A separate Sidebar operation epoch fences completion feedback after the review has closed for dispatch. Explicit preparation/cancel, native rebuild, page/facet/query change and disappearance retire that epoch even when no review is visible. An old failed move cannot dismiss a replacement review or publish an obsolete error. This retires only Sidebar feedback, never the original native Task, retained input or acknowledgement.
