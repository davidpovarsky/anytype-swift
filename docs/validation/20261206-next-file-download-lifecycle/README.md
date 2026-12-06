# Original file-download lifecycle — frozen native baseline

Claim1221198706377035, conv-255b921ab603498188a57fe1ea49dfdb, agent-3f0aa566e5f5467cb3a39b8f30884658.

The baseline starts from the current qualified root 5baee4c49c534328285437ecd2700d3e6943a053. Existing basename/collision preservation and all eight FileDownloaderPreservationTests are unchanged. This new lane addresses the original user-facing HTTP error-body handoff, callbacks after Cancel and URLSession terminal ownership. Existing Any/Heart/Journal/SDK/App producer ownership is preserved.

## Exact baseline adaptation

The only baseline product adaptation is an internal per-instance SessionFactory parameter on FileDownloadingViewModel. Its default expression is exactly the original URLSession(configuration:.default,delegate:delegate,delegateQueue:.main), with the original view model supplied as delegate. Removing this seam reconstructs the current original file byte-for-byte. Lifecycle and response behavior remain unchanged for the red baseline.

The twelve new tests use actual Foundation URLSession and real loopback NWListener HTTP endpoints. A separately owned delegate OperationQueue has underlyingQueue DispatchQueue.main; the global main operation queue is never suspended or modified. The observer forwards every received Foundation callback once with unchanged arguments and keeps the download temporary URL inside that same native callback. Deterministic cancellation calls the real MainActor didTapCancelButton after a genuine callback arrives and before forwarding to the original consumer. This is an explicit native-callback interleaving, not an actual UI tap recording or fabricated delegate event.

Ordinary successful/error/redirect/data paths remain independently tested. Terminal tests observe real native invalidation and destruction of the native forwarding delegate, not a settled Swift Task or a quiet interval. On failures, each owned session is explicitly invalidated, real callback/delegate cleanup is awaited, the loopback listener is stopped and only exact uniquely named fixture bytes may be removed. Undrained fixture inputs remain retained.

## Genuine source graph

The named OriginalFileDownloadValidation component recipe and OriginalLocImport match the earlier accepted native8 component exactly. Production ViewModel, Downloader and Output are symlinks to original App source; both test files are symlinked from AnyTypeTests. Full original AnytypeCore and Loc packages/manifests are consumed. There is no substituted UIKit, Foundation, SDK, storage, model or App module.

The old eight fixtures are preserved byte-for-byte. The first baseline gate selects only the twelve new methods; candidate qualification must retain identical new fixtures and cover the affected original eight when the actual product changes. Native commands, all inputs/dependencies, executed binaries, result bundles and all failures will be sealed before any cache reuse.

## Scope

The response policy remains narrow: reject HTTP non2xx before saving/handoff; preserve every2xx, nonHTTP original behavior and Foundation redirect behavior. No MIME/range/size validation is invented. Original Coordinator, FilePreviewMediaHandler and Output protocol stay unchanged.

Status: source baseline prepared; **12 new native tests NOT_RUN**. Existing native8 is historical bounded acceptance, not acceptance of new behavior. Full App, UIDocumentPicker, iPhone/iPad remain open. Native resource admission follows frozen source, separate owner coordination and current host measurements.
