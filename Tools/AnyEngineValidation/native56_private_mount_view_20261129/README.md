# Native56 private mount view — source checkpoint

The current component is `native56_mount_view.py`, Git blob `3fc57379e74400127a243f55227a1e3d042be5c5` (55,860 bytes; SHA256 `2ccc54d6b26d95dbeb8fe265b4544f151fc845ae3929f3e731fe90ad1a646cdc`). Root's mount/topology/API peer and N's separate lifecycle peer are complete. No namespace installation or native behavior is qualified by this source checkpoint.

## Behavior and ownership

After the aggregate has actually completed its source stage and original resource admission, one `Native56MountView` instance creates a private mount namespace. It retains writable ROOT and DEV mounts while changing their per-mount access-time policy to noatime, then creates six fixed readonly views. GOROOT and /usr remain executable; module, /etc, preparation and source views are noexec. Every view is nosuid, nodev and noatime.

The component reopens root, GOROOT, module, source and preparation through their final mounted paths and lends those five noninheritable descriptors. Old resource/source handles remain separately owned custody. The aggregate must adopt the new root binding, close all borrowers before the component, and treat any FAILED result or uncertain close as fatal.

The complete original, private-baseline and final mount tables are retained. Clone correspondence maps actual mount IDs and every internal parent edge. Only the distinguished root may terminate at an outside or self parent. Later verification permits exactly two containing-mount option changes and six self-bind additions.

## Exact source history and reviews

- `source-contract.json` and `source-map.json` describe the first complete reviewed tuple.
- `root-parent-zero-correction.json` applies the exact two-literal successor and effective contract to current3fc573. Root identified that unsigned parent ID zero can be valid at the distinguished root. Every mount ID stays positive, and every nonroot parent must still join a positive observed ID. No actual host failure is asserted.
- `history-first-complete.py` and `history-before-root-parent-zero.py` retain both complete predecessors.
- `peer-root-mount-semantics.json` and `peer-n-lifecycle.json` are preserved verbatim.

The correction's unchanged-definition list hashes function bodies without the staticmethod prefixes for ten methods. The original complete source map and N's decorator-inclusive comparisons, together with the exact whole inverse, prove those prefixes unchanged. This is a metadata precision, with no further code edit.

Only three pure functions are copied exactly from the Heart mount donor. The remaining source is explicitly new or adapted; there is no claimed whole-wrapper inverse. Historical donor files in this folder are defining sources, not an adopted aggregate runtime bundle. In particular, E's current resource-root adoption and complete aggregate owner remain separately controlled.

## Limits and pending actuals

The original owner callbacks and main/final resource policy remain mandatory. This component adds a ten-second setup cap, at most24 owned descriptors,65,536 cumulative operations, one mount-namespace unshare and at most15 mount calls. It enumerates no filesystem directory contents, creates no child or output payload, changes no network policy or resource limit, and never restores or unmounts the namespace.

`syntax-binding.json` binds the unchanged reviewed generic AST worker to only this current55,860-byte module. The received bundle and bound worker are retained. At this publication, the syntax invocation is pending Root's one dispatch; no supplied module is executed or imported by that worker. All other previously checked subjects are excluded.

Actual source/GNU/cache-release/resource admission, namespace installation, inherited f85 child policy, original process/result closure, and all selected native behavior remain external gates. The prior public-reader FD7 result is inherited from the exact base carrier and is not reinterpreted as a test of this class.

## Publication scope

These are downstream-owned validation controls on an additive isolated C branch above the unchanged public-reader evidence tip `e57460142436af481e141249d1c212c91911c4a4`. Existing application, upstream, SDK/ANY source maps, branches and evidence are preserved. Reversing the new prefix in the source tree restores the exact base tree; the separate publication receipt records the complete tree and ref joins.
