# Relative source-basket ordering — component implementation

Source base: `d9ee42e768e41aebd3fc532c888d5d87601a010b`.
Asana child: `1221179764330209` (IDEA01).

## User behavior

The basket displays filtered rows. Its Move up/down actions now derive their boundaries and neighbor from those visible rows. The row action captures source and neighbor UUIDs synchronously before its Task; the existing repository resolves both against a fresh metadata read. A disappeared source or neighbor fails instead of reusing a stale numeric index. Removing the moving row before calculating insertion handles either direction and preserves every other row's relative order.

An already adjacent order returns without rewriting metadata. A real reorder uses the original save and compare-and-set path, including cancellation and unknown-field guards; a conflict is surfaced without a blind retry. Ambiguous relevant UUIDs are refused. The existing numeric-index API remains available unchanged.

## Boundaries

Only the existing Workspace View/Model, additive relative-ID API in the original ResearchRepository, and one new test file change. Original repository source is byte-identical after removing the two additive declarations. Original native metadata store, owner, CAS implementation, canonical association policy, model mutation/read envelope, source fields and all retained T2/SDK/Journal authority remain unchanged. No new persistence or index is introduced.

The focused tests use the original repository through its existing metadata protocol and the original canonical association collection policy. The protocol fixture exercises races and cancellation; it does not stand in for a native owner or certify App/native writes.

## Qualification status

Implementation frozen; native execution is **NOT_RUN** at this commit.

Six new methods in `PinkhaResearchRelativeSourceMoveTests` are prepared: visible-neighbor and both-direction ordering with payload preservation; a queued intent after another window reorders; vanished/ambiguous captures; original CAS conflict preservation; unknown metadata/no-op behavior; cancellation before CAS. Existing accepted methods are not selected for replay. Separate grammar parsing is planned for the two changed App files.

Mounted iPhone/iPad context-menu behavior, native owner/Undo/ACL acceptance and whole-App acceptance remain open. Source inspection and package tests are not those gates.
