# Original document citation review and copy

Source-only feature on fbbae69ff389441fe9afd55f3be0b7e832b58384, continuing IDEA04. Claim 1221228953033234; conversation conv-255b921ab603498188a57fe1ea49dfdb; agent agent-30674a23edc04dc3b3771c6d255c64dd.

## User workflow

The existing study workspace exposes a read-only Document references sheet. Explicit Read calls the existing full-record readQuestionTopics supplier, which the original Coordinator already binds to listAssociationRecords and authorizeRead before/after. It displays only original .ref associations, retaining array order and each document/block/semantic occurrence without deduplication. Other kinds are counted. This is a snapshot of returned document records, not a library-wide or provider search.

The original TorahAssociationDisplayFormatter supplies localized/canonical/qualified labels, including its original custom-label/fallback policy. Format changes affect this transient view and its copied text only; no persisted global/document style is added. Full retained provider payload and metadata remain available for inspection. Invalid semantic metadata is explicitly identified without inventing a block/document fallback.

Copy one / Copy all displayed first performs the same original authorized full-record reread, matches the exact ordered public payload witness and generation, rechecks current format/locale/request, then synchronously validates the real native owner and invokes the unchanged original PasteboardHelper. No await separates those final checks and the clipboard invocation. It does not write document metadata or manufacture a durable ACK. Cancellation, stale reads, changed owner/snapshot, access invalidation and failed reads retire accepted Copy authority. Repeated canonical identities/editions remain separate; copied lists join the actual formatted labels with newline.

## Boundaries

Only the five allocated consumer/Core/test paths plus these documents are changed. Original Coordinator, suppliers, formatter, schema/repository, providers/index, clipboard helper, native editor and SDK are untouched. The toolbar entry is outside the edit-disabled add menu: original read authorization, not edit permission, governs it. No RPC, provider lookup or clipboard mutation runs from body rendering.

Ten Core methods use real original association/location/semantic-anchor models and the original formatter, covering full payload and Unicode witnesses, scope/locale/style, repeated provenance, stale loading/copy retirement, empty/refused records, and 4096 ordered occurrences. They are NOT_RUN at source publication. Original App typecheck, mounted sheet/clipboard/device behavior and actual owner/account/window lifecycle remain NOT_RUN. Grammar alone is not acceptance.
