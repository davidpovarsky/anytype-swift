# Callback lifetime successor R4 — source only

The genuine R3 outcome remains 3PASS/3FAIL, complete packet 6c208097db83721e7a46621bc306b130f70c205f9a0ba19457da7d45f5ad47d4. The actual native callbacks showed that Foundation can deliver an additional cancellation result, so a singleton callback expectation was invalid. R4 changes only the new six-method observer fixture and its documentation. Product, prior7, prior9, component manifest and original callers remain unchanged.

## Genuine retirement witness

The same per-instance test subclass calls native super once, passes the exact identifier, returns its actual Progress and forwards every actual URL/error unchanged. Each real callback receives a recorded invocation index and matching deferred return. Only the first actual payload is gated; native cancellation callbacks are not blocked or suppressed.

A CallbackLifetime object is created inside that override. After the override returns, only Foundation's actual completion closure owns the sentinel. The probe does not reference it, the provider or a Task; its native Progress reference is weak. withExtendedLifetime spans the entire original completion invocation and the deferred return observation. Sentinel deinit therefore observes release of the real completion storage after all invocations have returned. Test and cleanup code never call the retirement signal.

Task settlement and first callback return remain separate observations. Cleanup opens the gate and releases original producer completions, cancels and actually awaits owned Tasks, then explicitly cancels the actual native Progress held by a separate fixture owner. This cleanup cancellation may generate additional real callbacks; all must still be forwarded and recorded. After the real registration returns, all fixture-owned provider/Progress/registered Progress/Task references are cleared in separately returning methods. Only then does the test await actual callback-closure retirement. A timeout fails and leaves the owned filesystem fixture intact. This is not a claim of natural release without cleanup cancellation.

The direct positive control covers actual native success, the original provider error and native Progress cancellation. It checks exact returned Progress identity while alive, then matches every observed native URL/error identity and every delivered file byte sequence after real retirement. The five product cases preserve cancellation, published-file, source/neighbor, registration and24-request assertions. Exactly-one remains the original Swift Task result invariant; native callback count is measured and every callback must have its return. No quiet-window timing, fabricated final callback, global hook, product observer or replacement SDK is used.

## Native boundary

Six methods are NOT_RUN at this source freeze. Source SHA256 1f9015d074a3f538ca4ae69bcfd3ce1e359f98d592d11c729a4a6e1e6cdddcd3. Original App/device and deterministic mid-copy execution remain NOT_RUN. The next genuine Mac gate selects only the corrected six; the accepted prior16 sources and raw runtime remain untouched. No native allocation is made by publishing this code. Future admission uses the announced0.5GiB disk/1GiB RAM/40-process maximum and all actual peer/foreign reservations, with original cache locks and verified R3 preservation.
