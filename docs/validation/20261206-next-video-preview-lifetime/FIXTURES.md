# Genuine video-preview lifetime fixtures

Status: original R2 actually executed10 methods:5PASS/5FAIL/7assertions. Complete raw source/product/xcresult/movie evidence is sealed, with assertion-failure directory retention explicitly NOT_PROVEN. The next source-only helper always retains after actual drain; all ten method bodies/assertions and both product blobs remain unchanged. No native dispatch is authorized by this document.

The tests use the actual original VideoPreviewStorage actor and actual Cache.Storage from the application's pinned Cache 24e471 package. The only seam is dependency construction with the original concrete optional Storage and original key. Neither image generation nor Task creation is substituted. The original default initializer remains exact.

## Primary observations

- A direct real-cache/native-UIImage control checks that public removeAll releases an evicted UIImage without a service.
- A completed original preview must also be releasable after that same original cache operation.
- Replacing a real owned movie after eviction must produce the new movie's visible color.
- Removing a real owned movie after eviction must expose the original decoder's file failure.
- Distinct URL/size keys must release each completed image after eviction.
- The existing nil-cache path must not retain a previous successful movie indefinitely.

Weak UIImage observations and externally visible re-generation/error observations are separate. The test does not infer image release from dictionary size or merely mirror the one-line repair.

## Original controls

A cache hit after source removal remains valid before eviction. Thirty-two actual concurrent calls must return the same native image and cause one observed real Cache insertion. A failed real source can be retried after a real file appears. Sixteen concurrent Tasks include one genuinely self-cancelled caller; the original decoder's lack of a caller cancellation check is preserved rather than replaced with a new cancellation contract.

These ordinary concurrent calls do not instrument a deterministic mid-decoder cancellation or guarantee a particular actor scheduling order. The source review separately verifies that in-flight same-key joining remains unchanged.

## Native movie and cleanup boundary

AVAssetWriter writes two actual H.264 frames in a newly owned MOV file. An original requestMediaDataWhenReady callback runs on a private serial queue. Calls to append return before original markAsFinished/endSession and the supported native finishWriting(completionHandler:) call. The actual installed SDK documents callback invocation after native writing finishes, fails or is cancelled; the fixture reads the actual status in that callback. No fake native callback, manual substitute decoded frame, timer-success assumption, or global interception is used.

The test waits a bounded actual terminal expectation and a separate serial submission-queue fence. This fence does not assert retirement of the native callback block. Structured Task groups join every preview child. Every completed fixture is retained after all actual writer drains; timeout/error/incomplete-drain paths retain as before. No fixture cache or directory is deleted by this next-run helper, and no XCTestCaseRun.failureCount checkpoint decides cleanup. R2_NATIVE_BASELINE_AND_RETENTION.md records the prior limitation.

Original movies remain keepAlways attachments. Actual retained directories must be bound to native witnesses and their exact owner marker before separately authorized retirement. A32MiB retained-fixture allowance is included within the existing2GiB phase budget. No shared VideoPreviewCache directory is used by tests.

Pixel checks distinguish the deliberately red/green native movies; they do not claim byte-exact encoded media, ICC/HDR fidelity, or rendering performance. Full App, UIKit screen lifecycle, network assets and physical device acceptance remain separate.
