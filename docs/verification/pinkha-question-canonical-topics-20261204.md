# Questions: filtering by existing canonical topic associations

Asana child: `1221184648176169` (IDEA03/06).
Declared base: `e23f112a009f69c563c3d1614293cd6d7f2fe426`, including the qualified comparison insertion and original Backlinks intake.

## Requirement and behavior

IDEA03 requests filtering by subject, document and status; IDEA06 depends on the original canonical source hierarchy. The initial free-text question grouping proposal was withdrawn after reading those requirements and the original association contracts. This change introduces no question field, metadata migration, duplicate store or new topic identity.

The questions section can filter by a topic already linked to the current document, the question's current block, or its original semantic anchor. The choice intersects existing search, question kind and resolution filters, retaining the current question order. All topics preserves the existing behavior. The source basket's independent grouping control is unchanged.

Choices retain original provider/canonical identity and the existing localized display formatter. A selected topic is not silently reset to All when it disappears or a read fails. Loading, an accepted empty snapshot, unavailable records and a failed read have distinct presentation. Unusable records do not justify an unassigned or completeness claim.

## Original authority

The existing Coordinator supplies `AnytypeTorahAssociationRepository.listAssociationRecords` with its original Space/document. Its original read validation runs before and after the supplier. The Model calls that supplier under its unchanged native `readNative` / `EditorDocumentWriteOwner.performRead` envelope and validates original ownership again before publishing.

The new transient projection consumes the original `TorahStoredAssociationRecord` values. Exact UTF8 Space/object/block/provider/key values and original question UUIDs determine membership. Semantic membership uses `TorahSemanticAnchorAssociation.decoding` and the original exact `PinkhaSemanticTextAnchor` identity; no display string or text offset becomes an anchor. The original canonical-key/external-ID fallback is a view key only, without changing a payload.

Malformed or future semantic metadata, ambiguous record IDs and foreign scopes cannot create membership. Source-quote roles, unrelated kinds and targets without a current question are excluded. Original association items, labels, provenance and unknown fields are retained. There is no provider fetch, topic assignment or association mutation.

## Request lifetime and preservation

The read identity includes the successful question-snapshot generation and exact current question locations. Display text/status/order is not target authority. A new request clears earlier rows; only its exact generation can accept completion or error. Failed and cancelled reads clear their result. Same-repository access invalidation and disappearance retire publication synchronously. Original owner retirement is revalidated without substituting an owner or inferring access from cancellation.

Only three existing consumers change: Coordinator's additive read supplier, the Research Workspace Model and its View. The new Core projection/request state is genuinely used by those consumers. An inverse of the declared edits reconstructs every existing file's complete base bytes. Original ResearchModels, ResearchRepository, native store, session, semantic decoder, owner, save/CAS, transfer/insertion and provider methods remain unchanged.

## Qualification cutoff

**Source implementation only. Seven new native methods and three exact App grammar parses are NOT_RUN at this cutoff.**

Prepared methods cover the original canonical codec and document/block/semantic targets; exact-byte provider/key/scope separation; malformed/future/foreign/ambiguous records; original board filter intersection and ordering; actual location/read-generation identity; superseded and duplicate completion; and failure/cancellation/retirement. Constructed negative records are explicit controls, not provider observations or real native-owner substitutes.

Mounted App topic reads, permissions/account/window transitions, accessibility, iPhone/iPad and release acceptance remain open. The bounded Core methods and grammar checks cannot close those original product gates.

## Source review follow-up

The exact question-location input is constructed once when the original question reload accepts its snapshot, and cleared synchronously when that reload starts. Repeated SwiftUI View/row reads reuse this same immutable input. This preserves the original successful snapshot UUID and all location/cancellation semantics while avoiding repeated location-Set construction in a long document. The Core projection, seven prepared test methods, Coordinator supplier and View are unchanged. Native qualification remains pending.
