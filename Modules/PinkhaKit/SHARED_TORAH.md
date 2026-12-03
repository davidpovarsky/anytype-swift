# Shared original Torah sources

`PinkhaSharedTorahService` is application composition over the original PinkhaKit
Sefaria providers and Maktabah's original `OtzariaSharedZayitRuntime`. The same
service exposes the legacy workspace used by the existing Inspector and the
Core registry consumed by the common Hanlin contributor. It copies no engine,
installer, database, transport, authorization or source-association store.

The main Pinkha editor creates this service through `TorahSharedSources`; its
original search presenter now carries an explicit provider ID through results,
resolution, associations and request retirement. Switching providers invalidates
old search/open/link work. Only capabilities supported by that provider appear.
Otzaria reference suggestions use the original catalog; full-text search belongs
to the separately registered original Zayit provider. Nothing falls back online
when a selected local provider is unavailable.

`appGroup(attribution:)` resolves the original
`group.com.davidpovarsky.itorah` and production profile, then opens the genuine
index/database runtime under the original shared lease. No installation or
download occurs. The package pin is Maktabah
`ea148d6551f5068b51070f07a0281affd05fdb92`; exact-checkout native jobs may set
`OTZARIA_SHARED_CORPUS_ROOT`. The optional original iOS binary is enabled only
with the owner-verified package-relative `OTZARIA_ORIGINAL_ZAYIT_XCFRAMEWORK`.
Missing binary, entitlement or installation is an explicit unavailable state.
macOS does not advertise the absent original native search artifact.

Book resolution encodes the actual original read's provenance with the reader's
public mapper. It does not read the same lines again merely to obtain metadata.

`prepare()` must finish before installing the original Hanlin contributor.
Its returned provider IDs describe successfully registered engines. Missing local
sources do not prevent explicitly selected Sefaria reads. A failed local attempt
may be retried by a later user source request without starting a second runtime.
The caller still supplies the ORIGINAL session, source and consent checks;
preparation or a source envelope grants no authority.

The workspace verifier decodes original Otzaria provenance and performs a live
expected-source read before quote insertion, preserving edition, profile,
generation, actual segment and attribution. Sefaria uses provider-returned book
and edition metadata plus its documented exact language-family/version selector.
The existing native source/selection/edit authorization is rechecked after this
await. Original UI insertion and the separate association write retain their
existing partial-write uncertainty. No durable quote tool is advertised.

Three `SharedSourceCompositionTests` cover no-network capability preparation,
original exact-edition request selection and rejection of identical words from
a different edition. Three `SharedProviderSelectionTests` cover original routing,
opaque local references and provider-switch lifetime. They are newly authored;
the parent native runner owns their first execution and resulting receipts.
No real corpus, signed device or end-to-end model success is claimed here.
