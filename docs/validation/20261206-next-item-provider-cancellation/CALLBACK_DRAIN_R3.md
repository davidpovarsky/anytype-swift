# Actual callback-fence R3 failure retained

Source5154103c1802ecfd94184e0bb37a9c31f0f72015 was compiled and executed on the original Mac Catalyst destination. At 2026-12-06T06:51:46.267362+00:00, native process52263 exited65 without timeout: **3 PASS / 3 FAIL / 0 SKIP**. All5 measured inputs,4 original-source symlinks and both original uncompiled consumers remained exact.

The native result disproves the observer fixture's assumption of a single Foundation callback. The log records a real provider error followed by Foundation's native cancellation result; the observer counted2 invocations and its one-use expectation then threw. Two xctest crash records were reported. The 24-request method's first-return signal also could not establish that no later native callback remained. This is not evidence that the product settled its Swift continuation twice.

Every actual source, log, xcresult, original runtime product and binding is retained in the complete packet. A separate scan found no OS .ips files for the two exact observed xctest PIDs; the original crash evidence remains in xcresult/log. No native replay or source correction preceded the seal.

- Packet: /Users/m1/builds/pinkha-next-255b921a/item-provider-cancellation-evidence/original-provider-cancellation-callback-drain6-r3-catalyst.tar.gz
- Bytes: 111135440
- SHA256: 6c208097db83721e7a46621bc306b130f70c205f9a0ba19457da7d45f5ad47d4
- Members: 1721; internal manifest.json; every member verified.
- Raw log SHA256: fcea525a28ec030f0f2bec663486452231f3975537b2a27727637e7f2da8806f

The original helper, previous7 cancellation methods and9 preservation methods remain unchanged. The historical16PASS is still a raw result with the documented late-callback witness gap. Task1221198142985321 and cancellation integration stay open. The approved next fixture revision must observe the actual native completion-closure lifetime, record every forwarding/return, release only fixture-owned references, and prove real success/error/cancel controls. A retained closure is a failed/unknown drain, never a quiet-window success. No product-level observer, substituted callback, global swizzle or deterministic mid-copy proof is planned.
