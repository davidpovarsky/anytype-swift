# Original preview cache filename correction

The original reader looks for fileDirectoryName, which falls back to the object's actual ID when its name is empty. Both original writers instead used fileName. The candidate uses the reader's existing key for original files, original images and image previews. Display titles and the underlying model stay unchanged.

## Source lineage

The baseline is explicitly an extraction baseline, not pristine original source. The original file handler's persistence statements move into one synchronous internal throwing method in that same class. startDownloading calls it at the original point, retaining the network guards, atomic write, callback sequence and catch. A complete inverse recovers the pristine original bytes; the actual persistence statements match apart from indentation.

The candidate directly follows that baseline and changes only three filename expressions across the two original handlers. The entire fixture is identical across both commits.

## Existing App fixture

Ten methods in the original AnytypeTests target cover unnamed inputs with and without extensions, named/existing-suffix/Hebrew/decomposed Unicode controls, separate IDs, same-object replacement, file write failure without a false callback, exact supplied image data, the existing PNG fallback, and separate preview/original paths.

The tests use actual ObjectDetails, FileDetails, both original handlers and real temporary files. Before the sole original cached-reopen construction, a throwing guard requires the canonical regular file to exist. Thus a baseline cache-key failure cannot accidentally enter the original download branch.

The original image callback occurs after its last filesystem operation. The sink reads the actual bytes before publishing its record. This establishes completed file I/O; it is not a worker-thread join. On timeout or cancellation the fixture retains the participants and their unique paths and fails rather than racing cleanup with unresolved work. Empty-component baseline errors/assertions remain genuine errors; no result is invented.

## Acceptance status

Source prepared only. Swift/App/native, actual baseline/candidate outcomes, gateway/offline UI, QuickLook rendering and device acceptance are NOT_RUN. No replacement cache, model, network provider, App target or module is introduced. Core40 and Atomic10 keep their separate owners and gates.
