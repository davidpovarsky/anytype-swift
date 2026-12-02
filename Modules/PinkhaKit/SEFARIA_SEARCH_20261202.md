# Sefaria full-text search through the original provider

## Scope and source ownership

Task: PRO-02 / P2-02, Asana 1221075583825090.
Source base: public Anytype checkpoint aaade3aa0c28d722c91f4bd89739448de610c204
(tree 6944003f5e71a5e2cf0b592bef2629e553133366).
Branch: pro02/sefaria-search-20261202.
Google worktree: /mnt/development/projects/worktrees/pinkha-pro02-sefaria-search-20261202.

The delta changes only the original downstream PinkhaKit Sefaria client/provider,
its existing shared-registry registration, and focused tests in the existing two
test targets. The original shared service factory, reference suggestions, local
Otzaria/Zayit engines, Hanlin authority, editor, Unified Documents writer and
external bridge are outside this delta.

Fresh original Anytype develop was inspected as
7f4faf14b1d14274564a182c223d408527ce028f on 2026-12-02. That tree has no
Modules/PinkhaKit. The existing common repository is shallow and reports no
merge-base between that upstream commit and the public task checkpoint; this
packet does not invent ancestry or alter upstream history. These are downstream
package files, not original Anytype/Heart/protobuf changes.

## Original API contracts and identities

Official contracts:

- https://developers.sefaria.org/reference/post-search-wrapper
- https://developers.sefaria.org/docs/search-api
- https://developers.sefaria.org/reference/get-ref
- https://developers.sefaria.org/reference/get-versions
- https://developers.sefaria.org/reference/get-v3-texts

The following primary Sefaria source was read at immutable commit
c2d97b2ddba032999f402cebc8ca584204b0c404. This is contract inspection, not a
live service request or proof that a particular deployment currently runs it.

| Original source | Exact Git blob | Relevant behavior |
| --- | --- | --- |
| sefaria/model/text.py | c51aeac3fd6a61a3981554954d4fce812561d80c | Version.pkeys are title/index, direction and versionTitle. The old language field is an en/he direction bucket. Creation prevents collisions on the same key even if actualLanguage differs. Normalization deliberately avoids renaming an existing version during a metadata-only language correction. |
| api/views.py | 6315f0c961a2c56a8bd7721d9bd07b906b3e0a90 | RefView returns canonical normalized/index/url metadata and reverses all_context_refs(False, True). For an exact segment, the final returned ancestor is its original section_ref. |
| reader/views.py | de3ceb37c21d83f07b4f5f14ad266faea35e8e24 | The search wrapper executes the existing Elasticsearch query helper; versions_api parses the actual Ref and returns its original version_list metadata. |
| sefaria/helper/search.py | 4b3b7d092c4b1d4dd98feb1f8f90f5f4e19af25d | The wrapper accepts start/size, selected source fields, original analyzer/slop and score options, and applies the requested service offset. |

Persistent editionID stays byte-for-byte the existing sorted-key JSON containing
language, title and optional family. actualLanguage is validated transient
metadata; a correction to that classification does not mint another source
edition or rewrite a saved association. No codec migration, UI identity upgrader
or global ref-to-edition map is introduced. The three-field encoding remains
compatible with the existing Pinkha and Notebook registration. At immutable
Maktabah e9e5a798/public541e120f, the original adapter instead emits
{language, actualLanguage, versionTitle} and omits sectionRef for exact segments.
That adapter needs its separately owned strict-source adoption; this change
does not upgrade or silently reinterpret any older opaque Maktabah reference.

The direction bucket never supplies a guessed language family. Search resolves
a unique original version record for the actual index/ref and exact version
title/bucket, requires real actualLanguage and languageFamilyName metadata, and
checks the original direction. Missing or ambiguous metadata refuses the Sefaria
page.

## Production call path

The existing PinkhaSharedTorahService retains its same SefariaTextProvider and
same SefariaClient. Its existing make(texts:relationships:baseURL:) registration
now advertises search and routes the original Core search closure to that text
provider's additive search method. There is no second provider registry.

SefariaClient.postSearch sends the read-only JSON POST to api/search-wrapper.
It calls the same private send path as the original get API, preserving the
original transport, retry delay, cancellation and endpoint-only request metrics.
This is deliberately not a public, automatically retried mutation API.

A search page fetches ref metadata and version metadata for each distinct
original reference, with at most four reference groups active. Identical
ref/version/bucket hits share that metadata and are deduplicated using exact UTF-8
keys. Only versions requested by that page survive the child metadata task.
Search previews use the existing SefariaJSONText formatter. A snippet is never
used as citation text.

For an exact segment, the actual canonical ref, index and returned section
ancestor construct the same source identity that an exact v3 text read returns.
Non-segment, changed-canonical or unsupported metadata fails closed; there is no
colon/daf parsing to invent a reference. Original url_ref and version direction
produce an origin-confined source link through the existing client URL builder.

Full text is fetched only when opening/citing the source. The new
fetchText(reference:exactEdition:) selects the actual family and named version,
explicitly disables fill-in, and rejects warnings, a mismatched version or
multiple returned versions. Before the original decoder combines Ref indexes
and navigation with v3 text, the strict path requires exact UTF-8 equality of
the requested canonical reference, Ref.normalized and v3.ref. It also requires
Ref.index_title to equal the same returned v3 indexTitle/book field used by the
original source-identity adapter. These are actual API fields, not parsed or
reconstructed references. It never requests the source fallback. The existing
fetchText(reference:request:) signature and its legacy fallback behavior remain.

The shared registration uses expectedSource first, then sourceContext, to select
that strict path. Core still verifies exact first-open equality and the original
book/edition/profile/generation context on adjacent reads, including exact
returned canonical reference equality with the requested adjacent reference.
The additional provider guard closes the narrower metadata/text mismatch before
the original decoder uses the metadata's indexes and navigation; it does not
claim that Core previously allowed any different returned canonical reference.
The real original
text decoder/formatter, raw provider payload, text license and version metadata
remain the source of read/citation output.

## Bounds, pagination and honest failure behavior

- Query: at most 4,096 UTF-8 bytes; limit: 1–100.
- One POST plus two metadata GETs per distinct ref; zero text GETs for search.
  The inherited retry budget applies to each request. The default 25-hit page
  therefore has at most 51 logical HTTP requests before retries, not 25 text
  downloads. This is a code bound, not a measured latency result.
- At most four concurrent ref groups, each joining its original two metadata
  requests with structured cancellation.
- Decode limits: search and strict text 4 MiB, ref metadata 256 KiB, versions
  metadata 2 MiB; at most 512 version records per ref, with only requested
  versions retained. These checks occur after the original transport returns
  Data; they do not claim streaming receive-buffer enforcement.
- The service offset uses raw hit count, including duplicates. A cursor binds
  the exact UTF-8 query digest, limit, original provider instance and bounded
  offset. Cursor size stays below Core's existing 2,048-byte limit.
- Pagination stops at the existing 10,000-result search window. The public
  service supplies no point-in-time index token here; successive online pages
  are not claimed to be an atomic snapshot of an unchanged remote index.
- Core remains the sole all-provider cursor aggregator. Without explicit network
  permission, Sefaria produces the existing networkDisabled provider failure
  and no HTTP call. A Sefaria metadata/response error fails that provider page;
  other local providers' hits remain in Core's partial result.
- Structured cancellation joins the original requests and prevents late results
  from being published by this adapter. No detached worker, polling loop or
  alternate networking stack is added.

## Required coherent SDK input

The original PinkhaKit package at aaade still defaults to Kit
968893c1eb902b7a78e227cb6df9aa26980f96f2. This delta requires the separately owned
Kit follow-on that adds TorahReadRequest.sourceContext and
TorahSearchHit.editionDisplayName. The parent owns the coherent exact pin and
publication; running this source against the older default pin is not a valid
qualification. The existing TORAH_INSPECTOR_KIT_ROOT override may select the
parent's exact immutable Kit candidate.

The two existing PinkhaKit test targets and production targets are retained.
PinkhaSharedTorah also retains its original Maktabah OtzariaSharedCorpus and
OtzariaSharedZayit products, with the existing OTZARIA_SHARED_CORPUS_ROOT override.
No mini SDK, copied native binary, extra package graph or replacement engine is
needed. The parent must use the original dependency/materializer and artifact
provenance already admitted for that target.

## Focused controls and handoff

Status: authored, NOT_RUN by this agent. No Swift/compiler, Native, simulator,
live API or corpus operation has been executed for this delta.

Parent-only filter, from the original complete package with coherent dependencies:

    swift test --package-path Modules/PinkhaKit --filter 'SefariaSearchProviderTests|SefariaSharedSearchRegistrationTests'

| Existing target / new method | Cases | Boundary |
| --- | ---: | --- |
| PinkhaKitTests / searchPostReusesOriginalRetryPath | 1 | Original POST body, original retry/metrics, no metadata for an empty page |
| PinkhaKitTests / metadataOnlySearchDeduplicatesAndPagesOriginalOffsets | 1 | Same-ref metadata reuse, actual Arabic family despite he bucket, original offsets, no full text |
| PinkhaKitTests / cursorsBindExactQueryLimitAndProvider | 1 | Exact Unicode bytes, provider lifetime, limit, bounded cursor and no I/O on rejection |
| PinkhaKitTests / missingOrAmbiguousLanguageNeverSelectsFallback | 2 | Ambiguous edition and missing real family |
| PinkhaKitTests / inconsistentServiceIdentityIsRefused | 3 | Changed canonical ref, section masquerading as segment, timed-out service response |
| PinkhaKitTests / exactEditionReadRejectsFallbackWarningsAndLanguageChange | 4 | Missing edition, wrong edition, explicitly captured transient language mismatch, warning |
| PinkhaKitTests / exactEditionReadRejectsInconsistentReferenceMetadata | 4 | Same-book metadata/text reference mismatch and independent metadata/text index mismatch before decoding |
| PinkhaKitTests / exactEditionReadUsesOriginalFormatterAndMetadata | 1 | Original display formatter, raw payload and actual metadata |
| PinkhaKitTests / cancelledMetadataStopsTheOriginalSearchRequest | 1 | Cancellation reaches and joins the original suspended request |
| PinkhaSharedTorahTests / searchReadAndCitationPreserveTheExistingEditionBytes | 1 | Actual service/registry round trip, original three-field bytes, classification correction, exact citation |
| PinkhaSharedTorahTests / sourceContextNavigationUsesTheSameOriginalEditionWithoutFallback | 1 | Original adjacent read retains edition and rejects fallback |
| PinkhaSharedTorahTests / failedSefariaPagePreservesOtherProviderHitsAndTheNetworkGate | 1 | No-network admission and original partial-provider failures |

There are 12 new methods and 21 constructed test invocations. They are focused
controls for this new adapter, not a second search engine or replacement for
existing Core/provider suites. They cannot satisfy live Sefaria availability,
real-corpus performance, signed App Group, native Sheet or multi-app acceptance.

Source whitespace/inventory verification is separate from compilation. The exact
authored file hashes are in SEFARIA_SEARCH_SOURCE_INVENTORY.json. Parent review,
coherent pinning, Native qualification and PRO03 final integration remain distinct.
