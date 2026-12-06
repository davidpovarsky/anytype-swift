# Original media cache heating: current intent and ordered operations

Status: source implementation and fourteen original-type fixtures are published for review. No compiler, native tests, middleware RPC, mounted App or device result is claimed.

Asana: https://app.asana.com/1/1219597879016953/project/1219604672449660/task/1221204782465094

## Original reachable problem

The original ChatMessagesStorage and DiscussionMessagesStorage each call MediaCacheHeatingService both from visible-range subscription updates and from attachment-detail callbacks. Both callers and the service are actors. An actor can accept another call while an original file-service RPC is suspended. The old implementation derived a desired set before that suspension and later cancelled downloads against that stale set. An old A update could therefore cancel B after a newer B update had succeeded.

FileService exposes only scheduleCacheDownload(fileObjectId:) and cancelCacheDownload(fileObjectId:). Its original implementation sends that unchanged fileObjectID to the original ClientCommands. There is no per-request backend token, reference count or exclusive ownership contract to invent. In particular, an old cancel of X must finish before the service starts a replacement schedule of X.

## Exact allocated scope

- Original MediaCacheHeatingService.swift: current desired intent and ordering of its actual awaited operations.
- ServicesDI.swift: only the mediaCacheHeatingService construction expression. It still resolves the original fileService supplier per service instance.
- New MediaCacheHeatingServiceTests.swift, containing fourteen methods.
- This validation directory.

The original FileService, ClientCommands, Lib, models, SDK, Auth, FileActions and Chat/Discussion consumers remain unchanged. All other ServicesDI bytes remain unchanged. The separately qualified SpaceRecency source and caches stay immutable.

Root source allocation 42ebc32beb702406ac0ef4dbabb4ebcb17c5668c4528e8a4da76faf8d26ee851 binds the actual four-path task to current root 1e640c7058d04649cd826a05cefc3258be79baf7. Source budget is 64 MiB disk / 256 MiB RAM; no native budget is allocated.

## Source phases

The baseline changes only the original dependency constructor and its one factory expression, then adds the same fourteen fixtures. The inverse seam recovers the complete original service blob 198a7f34cc47dba10dd08c6b739dce0b5fce91ff. Neither original public async method body changes in that phase.

The candidate adds one actor-owned FIFO permit. Each explicit update, including cancelAll, synchronously records the latest desired IDs and a local revision. The original caller Task then acquires the permit. It checks the revision after acquisition and before each further RPC. A stale caller returns the permit without dispatching further work.

A real successful schedule is always recorded after the await, even if a newer intent arrived during that suspension. This allows the next holder to cancel the actual old schedule. A cancellation finishes and its original tracking removal occurs before the next holder can schedule the same ID. The original best-effort removal after a cancellation error is retained; an error is not represented as a proven backend cancellation.

Each admitted revision computes finite schedule and cancellation sets. A persistent scheduling error is attempted once in that update; a later explicit update can retry. There is no implicit retry loop or replacement worker Task.

The permit does not create a new cancellation policy. The real caller Task remains cancelled if it was cancelled. A current cancelled caller can reach the original dependency with that context intact, as before; a stale queued caller dispatches nothing. No prompt completion of a noncooperative dependency is claimed. Every returning or throwing path gives the permit to the next actual waiter.

## Genuine fixture boundary

The tests use the actual original ObjectDetails, DetailsLayout, BundledPropertyKey, Google_Protobuf_Value and complete FileServiceProtocol. The original model constructor and resolvedLayout interpretation are checked before a test call. The protocol actor records actual entry/return events, cancellation context, bounded continuations and explicit configured success/error outcomes. Those outcomes are unit-test boundaries, not middleware acknowledgements.

The methods cover original image filtering and duplicate IDs, late success and late failure, cancelAll during schedule, the same ID becoming desired during cancellation, a superseded queued update, persistent schedule errors and later retries, original cancellation-error bookkeeping, independent service instances, cancellation before entry and while queued, stale cancelled waiters, and a 32-update final-intent sequence.

For deterministic admission while an RPC is held, the fixture uses actual protocol entry or actual completed caller on the original baseline. On the candidate, an actor-isolated, test-only Mirror observation sees the actual latest desired set and queued permit waiters. Both exact known stored-property shapes are checked; unknown shapes throw. The observation only decides when the fixture may release an external gate. Expected results come from original protocol operations and their recorded effects, not a copied implementation or production observation API. This witness is explicitly pending independent source review.

Every real caller Task and Task.value observer is retained. Cleanup opens all current and future dependency gates and all start gates, then waits for those actual Tasks and operations to finish. Complete event records are attached with keepAlways. An incomplete drain or failed evidence capture retains the fixture; no asynchronous failure-count inference controls retention. No user files or unrelated defaults are read.

## Ownership and limits

The same-scope audit read 223 Asana records and notes, both open PR changed-path lists, current heartbeat/inbox evidence and all observed exact service/factory locations on three hosts. All 146 observed HEAD factory blocks and 26 physical factory blocks matched the original expression. Truncated discovery, unavailable repositories and the private backup permission error remain UNKNOWN and held. This is not a claim that every historical registration is active or that unobserved work has been released.

Source review cannot qualify the full Services / ProtobufMessages / original Lib runtime graph. A genuine native route, actual toolchain and full dependency/resource closure must be separately reviewed and admitted. No copied DTOs, replacement Lib, fake callbacks, pin relaxation or producer rebuild is permitted. Baseline and candidate outcomes remain NOT_RUN.
