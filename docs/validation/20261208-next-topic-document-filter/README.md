# Local filtering of the original collected-group document review

The existing explicit group read can return thousands of documents and many links from repeated captures. This change adds local search and an exact captured-source facet to that same accepted review.

`PinkhaResearchTopicDocuments.filteredDocuments(matching:sourceID:locale:)` AND-matches whitespace-separated terms against original title, snippet and source-reference fields. Case and diacritics affect display matching only. A source facet uses the original capture UUID, so repeated references, providers and editions stay separate. With a facet, only that capture's records can satisfy search terms. An unknown UUID returns no results.

Each matching document is returned intact: original identity, order and every target remain. Coverage, failure reporting and the complete captured input are not filtered. The native list shows source ordinals, provider/edition labels, visible/total count, clear filters and a distinct filtered-empty state. Search performs no repository or provider work.

The original sequential reads, explicit retry, generation and access retirement, full hidden-capture validation, and freshly authorized opening remain. Retiring the screen also clears its local filters. WorkspaceModel/View and provider/index/SDK/capture code are unchanged.

## Source and qualification

Three source paths only: existing TopicDocuments Core and View plus the new TopicDocumentFiltering test class. All ten existing TopicDocuments tests are byte-exact. Ten new genuine Core tests cover empty/AND/diacritic matching, byte-distinct identities, repeated capture editions, unknown facets, partial coverage, all fourteen DTO fields, hidden input invalidation, fresh target and late-result rejection, and a 64-capture / 4,160-document / 8,192-target case.

These are frozen test sources. Core20, App grammar/typecheck, mounted iPad/iPhone, RTL/VoiceOver and timing measurements have not run for this continuation. Source inspection does not qualify those gates.

Current owner is the original agent30674/runb757 under IDEA06 claim1221199780544618; the new narrow child is1221282218947635. The single authorized three-host owner read closed all2,157 recorded command groups and its GCP controller/transports. Exact-scope conflicts and exact-scope unknowns were zero; unrelated missing/truncated/unknown owners remain held. Original remote reader self-absence was not separately observed.

Full raw ownership/configuration/HB receipts remain private on GCP. Public source and safe summaries cite their exact hashes; no complete public copy of foreign ownership data is claimed. The full text inverse preserves the original source, and no historical source, lease, cache or archive is changed.
