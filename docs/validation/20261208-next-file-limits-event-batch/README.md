# FileLimits: preserve the remainder of an event batch

Task: 1221292564197486. Original shared source: 83eac610282470663ef9ae493070ee4576f07d49.

## Product correction

The original FileLimitsStorage subscription receives global middleware batches after a single initial NodeUsage snapshot. A fileSpaceUsage event whose Space is absent from that snapshot currently returns from the whole handler. Later local usage, limit and known-Space updates in the same batch are lost.

The candidate skips that one unknown-Space event and continues in the existing order. It does not create an unknown Space row. The original first matching Space behavior, all numeric clamps, every model field, publisher and protocol remain intact.

This is a concrete source-path defect. No current App incident or P0 cause is inferred from it.

## Original dependency boundaries

The internal initializer accepts the initial NodeUsage load and original async event-registration callback. The unchanged no-argument production route resolves the same shared FileActionsService and uses EventBunchSubscribtion.default.addHandler. The original setup Task, weak capture, nested MainActor Task and AnyCancellable lifetime remain.

The fixture supplies real NodeUsageInfo/NodeUsage/SpaceUsage values and real protobuf MiddlewareEventMessage/EventsBunch values to the actual storage. It receives publications from the actual Combine publisher. It does not replace global DI, call an RPC, mutate a production cache or reimplement the event reducer.

## Seven genuine App-hosted fixtures

- Unknown first Space preserves later node and known-Space events.
- Unknown middle Space preserves updates on both sides.
- Repeated unknown Spaces preserve the final value of repeated known-Space updates.
- Unknown last Space does not suppress the following valid limit event.
- An empty Space snapshot still accepts later node events.
- UInt64.max retains the original Int64 clamping behavior.
- An all-known control preserves first-match behavior for duplicate Space IDs, row order and all metadata.

Every fixture waits up to two seconds for actual registration, then for an actual final limit publication. A discarded final event fails that boundary; no sleep or scheduler yield stands in for observation. Full node fields and every Space field/order are asserted. The same terminal marker has a different value from the initial snapshot.

## Evidence and acceptance boundary

Six indexed whole-file forward/reverse source operations are retained in product-whole-inverse-r1.json, with the exact diff and source-conservation proof. The narrow dependency seam is part of the candidate source; the fixtures are not claimed to compile unchanged against an old source that lacks that initializer.

All seven methods are **NOT_RUN**. No Swift compilation, App launch, Native acceptance, device, sync-server or performance result is claimed. Original App-hosted execution requires separate coordinated allocation. The task stays open.

Fresh Asana/Git/HB and one original bounded ownership read per host found no conflicting exact dirty/different source or proposed fixture. All 2,609 observed child groups and three transports closed. Unknown registrations and bounded discovery limits remain protected. Only the sanitized own summary and exact hashes of private originals are published; raw foreign ownership data stays private.

Owner: agent-e5f3e53795564c35a8d9e0db3f7368b4 / chat-3c33b21eeb3f4aae90058dc1f3074308.
