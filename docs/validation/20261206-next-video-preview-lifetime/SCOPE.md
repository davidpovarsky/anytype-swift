# Original video preview completed-task lifetime

Claim: 1221201902031935. Owner agent-3f0aa566e5f5467cb3a39b8f30884658; conversation conv-255b921ab603498188a57fe1ea49dfdb. Qualified base 5a11a929ec4a5e4127b1c4e0872dd16ac315f58c.

Status: source implementation and genuine fixture preparation only. Compiler, runtime, App, and device acceptance are NOT_RUN. Native allocation is zero; source forecast is 64 MiB disk and 128 MiB RAM.

## Narrow original scope

Only original VideoPreviewStorage.swift, new AnyTypeTests/Services/VideoPreviewStorageLifetimeTests.swift, and this named documentation directory. Original MessageVideoView, ServicesDI, Cache dependency, SDK/Heart/Journal and existing tests remain outside the allocation.

The existing singleton keeps a dictionary of Task<UIImage, Error> values. Failure removes the entry, but success leaves the completed task and image result in the dictionary. This keeps previews alive independently of the original Cache.Storage memory cache. It can grow with the number of distinct video URLs and requested sizes.

The repair retires the completed successful task before returning its image. The original actor still coalesces concurrent calls for a key, stores successful images in the real Cache.Storage, and retries after a failed generation. Original cancellation and synchronous AVAssetImageGenerator behavior are preserved. This work does not redesign decoding, cancellation, account policy, file identity or cache expiry.

The original memory configuration has countLimit 100; its NSCache limit is a cache policy, not a promise of an exact eviction schedule. The original disk maxSize 30 MiB remains unchanged configuration. This component does not claim newly implemented disk pruning or exact whole-App memory savings.

## Genuine baseline seam

The original default initializer remains byte-exact. A second internal initializer accepts the existing concrete Cache.Storage<StorageKey, UIImage> optional, and the existing key type becomes internal for genuine unit fixtures. The fixture can therefore create and evict only its own actual Cache instance. No alternate storage protocol, fake cache, renderer closure or production observation API is introduced.

Both baseline and candidate use the same seam and tests. The baseline retains the original success/failure algorithm exactly; only the candidate removes the successful task entry. Native comparison must not assume the baseline fails before it actually runs.

## Ownership and provenance

Original file blob 07cfda11bf4492c8da5c1655823dc8a1aa6e2282, SHA256 9be9a9c70b339609154a3962f254c0c8cbc438607f61816e7b71cb3c61f61993, is identical in this qualified base, original producer f34d0ffecf613c1219ac5bab00ae2bde2ca03507 and freshly read anyproto upstream develop 7f4faf14b1d14274564a182c223d408527ce028f. Original upstream authorship is retained. The exact application dependency is Cache 7.4.0 at 24e47109e31b2031cb26e25cc1b81b607496066c; its full original Package.swift has no package dependencies.

Fresh audit read 119 current project tasks with notes, the engine and performance parents, current Heartbeat and open GitHub PR searches. Premium search returned payment_required; ordinary paginated task reads and quick search provided the recorded fallback. No competing scoped claim was found. Exact-path checks covered Mac1 103 worktrees/18 canonical Git stores (126dc95c), Mac2 53/37 (e6127591), and GCP 30/1 (000c8018). One historical missing alternate object store prevented a HEAD tree read; actual index and materialized original file matched 07cf and the new paths were absent (e9228f20). The failed read is retained. Earlier missing registrations remain UNKNOWN; none is treated as an ownership release.

## Intended native boundary

Real AVFoundation movies and UIImage previews will exercise the original source and full unchanged Cache package. Each fixture owns a unique directory and cache, observes the original cache's public behavior, drains its actual Tasks and movie writer, and retains evidence on failure. Image lifetime and regeneration after real eviction are primary assertions; concurrent same-key success, failure retry, nil-cache fallback and the unchanged cancellation boundary are controls.

Mac1 installed Xcode 27.0 UIKit Catalyst and AVFoundation declarations have been read and hashed. This establishes installed source dependencies, not a successful compile or runtime. The finite original-component runner and source/dependency closure must be frozen, reviewed and admitted before any native dispatch. Full App, video-network behavior, UI, physical-device and performance-soak acceptance remain separate.
