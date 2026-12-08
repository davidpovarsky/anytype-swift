# Original Home picker search lifetime

Task: 1221277464199043. Owner: agent-8af61d3d52e94198b2d2a0e250635bbb, conversation conv-255b921ab603498188a57fe1ea49dfdb.
Qualified source: 83eac610282470663ef9ae493070ee4576f07d49. Original upstream: 7f4faf14b1d14274564a182c223d408527ce028f. The original VM is byte-identical at both.

## Original product correction

The original SwiftUI view uses a task keyed by searchText. The RPC layer already supports cancellation. That alone does not bind a completed success/error to the newest Home search while the MainActor caller is waiting to resume, or cover an input change before SwiftUI delivers cancellation.

The existing VM now captures the query and one UUID per original search call. It verifies current request, current query and task cancellation after the unchanged 300 ms debounce and before either success or generic-error publication. Same-query new requests and A-to-B-to-A requests retain distinct identities. Older successful responses cannot replace current results, and older errors cannot erase them or mark an obsolete search completed.

Only this existing search function and one private observation-ignored UUID are changed. The original View, SearchService, SearchMiddleService, Invocation, withUncancellableHandler, all original homepage persistence/actions and Space/account storage remain unchanged. No alternate search implementation or host is added.

## Acceptance source

Twelve tests in the original AnytypeTests target exercise the actual VM and actual SearchService. Only the existing SearchMiddleServiceProtocol boundary supplies controlled async completion order. They cover current success and deleted/archive filtering, current failure, uncancelled stale success/error, changed input before replacement search, same-query attempts, A-to-B-to-A, cancelled success/error, original debounce cancellation, and changed input during debounce.

The fixture uses the pinned Factory 2.3.1 shared-registration push/pop mechanism. It does not replace/reset singleton SpaceViewsStorage, accounts or global caches. Every fixture-created task is cancelled and drained, every pending continuation is retired, and original shared registrations are restored on success or thrown test failure. Requests use a fresh fixture-only Space ID. All waits retain a five-second bound; the production debounce is not shortened.

This is component acceptance source, not real-network or mounted App acceptance. Swift compilation, all baseline/candidate cases, mounted App and physical-device checks are NOT_RUN. The fixture is identical in isolated baseline and candidate commits; the original App owners retain build/execution ownership.

## Provenance and ownership

Root authorized this exact original VM plus new fixture after fresh Asana/Git/Heartbeat and the original bounded three-host ownership observations. All 2,483 observed child groups closed; no exact dirty path, existing fixture or competing exact claim was found. All unknown registrations and discovery truncation remain protected. The complete private observation is referenced by SHA4737b7dd6a19bfb648e64ad2e9e621834279a7d37604a3a7974dbf1bc4441a07; raw registrations remain on GCP/Mac. Public evidence contains own source and scoped hashes/counts only.

The whole-source proof contains all five forward/reverse operations and protected original input hashes. Source160 MiB disk/256 MiB RAM, Native0/App0. No shared ref, original producer or global exception register is changed.
