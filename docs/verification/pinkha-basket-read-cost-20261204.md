# Original source-basket read cost: bounded baseline

Asana child: `1221186325746245` (IDEA01 and QL05).
Declared baseline base: `e23f112a009f69c563c3d1614293cd6d7f2fe426`.

## Source finding and boundaries

The existing public `PinkhaResearchRepository.sources()` reads the original metadata, decodes version one, obtains the canonical document associations, and calls its private `sources(_:canonical:)` projection. That projection finds the first canonical association matching each stored row by Swift String equality. A basket containing many different association IDs therefore scans that canonical array repeatedly.

This leaf adds one new test fixture and this report. **Product source is unchanged; no optimization or performance result is claimed.** The complete original Repository remains SHA256 `055f72960e8e4250f3f528db66eb8c0443754dd9fc2c8df1946ad05d54b157ef`, Git blob `806dfd189bc30ba71cec315a761a9a541c034eb5`. The original owner, metadata adapter, public read order, store/CAS/save functions, schema, provider and T5 index are untouched.

The native metadata adapter validates the key and native ownership and returns the original string value without imposing a local count/byte cap. That does not establish a backend storage-capacity guarantee. The proposed 512/2,048 rows are bounded inputs to the original Core decoder/projection; the test does not publish them to a native document or claim that an actual backend stores that size.

## Four new methods

- Measure three public-repository reads at each of 512 and 2,048 canonical/metadata rows. Record row counts, UTF8 metadata bytes, monotonic elapsed seconds and output hash. Construction, output encoding and exact equality assertions are outside the measured interval. There is no brittle wall-time threshold.
- Preserve first-match Swift String behavior, including composed/decomposed association IDs, duplicate canonical IDs, a missing association, repeated stored UUIDs, row order, captured payload/context, labels and unknown fields. A single previously retained public Sefaria fixture is reused by exact hash only for the new projection control; no provider request or earlier accepted method is repeated.
- Refuse an invalid first matching canonical item even when a later valid duplicate exists, while leaving an unrelated invalid item unselected.
- Preserve metadata-error precedence, the required canonical read even for an empty basket, and the distinction between a failed read and a successfully accepted empty result.

The new private read fixtures implement the existing metadata/association protocols and count calls. Every attempted mutation throws, and every test asserts zero writes and zero unexpected block reads. They supply fixed component inputs; they are not a substitute native store, native owner or permissions service. The actual decode, first-match selection, model construction and error ordering execute in the original production repository.

Large-scale canonical references are explicitly synthetic fixture identities, not asserted Sefaria references or downloaded source content. The retained original capture remains unchanged at `PinkhaSefariaGenesis126Miqra20261204.json`, SHA256 `d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114`.

## Execution status

**Four new native methods: NOT_RUN.** No compiler or benchmark was dispatched for this source cutoff. The original full PinkhaKit package and unchanged original dependency will be used under a separately admitted jobs1 lease. Previously accepted suites will not be selected again.

Only after baseline evidence and independent source review may a subsequent leaf change the private read-projection lookup. Any candidate must keep these frozen controls and all original public read/native/store/save/CAS bodies, first-match semantics, input/output bytes and zero-write behavior. Native engine persistence, permissions, cold reopening, multiple clients, actual mounted UI and release acceptance remain separate.
