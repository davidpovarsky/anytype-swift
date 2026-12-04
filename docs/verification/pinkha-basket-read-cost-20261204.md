# Original source-basket read cost: bounded baseline

Asana child: `1221186325746245` (IDEA01 and QL05).
Declared baseline base: `e23f112a009f69c563c3d1614293cd6d7f2fe426`.

## Source finding and boundaries

The existing public `PinkhaResearchRepository.sources()` reads the original metadata, decodes version one, obtains the canonical document associations, and calls its private `sources(_:canonical:)` projection. That projection finds the first canonical association matching each stored row by Swift String equality. A basket containing many different association IDs therefore scans that canonical array repeatedly.

The original implementation cutoff adds one new test fixture and this report. **Product source is unchanged; no optimization is included.** The later measured baseline is recorded below. The complete original Repository remains SHA256 `055f72960e8e4250f3f528db66eb8c0443754dd9fc2c8df1946ad05d54b157ef`, Git blob `806dfd189bc30ba71cec315a761a9a541c034eb5`. The original owner, metadata adapter, public read order, store/CAS/save functions, schema, provider and T5 index are untouched.

The native metadata adapter validates the key and native ownership and returns the original string value without imposing a local count/byte cap. That does not establish a backend storage-capacity guarantee. The proposed 512/2,048 rows are bounded inputs to the original Core decoder/projection; the test does not publish them to a native document or claim that an actual backend stores that size.

## Four new methods

- Measure three public-repository reads at each of 512 and 2,048 canonical/metadata rows. Record row counts, UTF8 metadata bytes, monotonic elapsed seconds and output hash. Construction, output encoding and exact equality assertions are outside the measured interval. There is no brittle wall-time threshold.
- Preserve first-match Swift String behavior, including composed/decomposed association IDs, duplicate canonical IDs, a missing association, repeated stored UUIDs, row order, captured payload/context, labels and unknown fields. A single previously retained public Sefaria fixture is reused by exact hash only for the new projection control; no provider request or earlier accepted method is repeated.
- Refuse an invalid first matching canonical item even when a later valid duplicate exists, while leaving an unrelated invalid item unselected.
- Preserve metadata-error precedence, the required canonical read even for an empty basket, and the distinction between a failed read and a successfully accepted empty result.

The new private read fixtures implement the existing metadata/association protocols and count calls. Every attempted mutation throws, and every test asserts zero writes and zero unexpected block reads. They supply fixed component inputs; they are not a substitute native store, native owner or permissions service. The actual decode, first-match selection, model construction and error ordering execute in the original production repository.

Large-scale canonical references are explicitly synthetic fixture identities, not asserted Sefaria references or downloaded source content. The retained original capture remains unchanged at `PinkhaSefariaGenesis126Miqra20261204.json`, SHA256 `d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114`.

## Original implementation status

At the original implementation cutoff, **four new native methods were NOT_RUN.** No compiler or benchmark had been dispatched for that cutoff. The original full PinkhaKit package and unchanged original dependency will be used under a separately admitted jobs1 lease. Previously accepted suites will not be selected again.

Only after baseline evidence and independent source review may a subsequent leaf change the private read-projection lookup. Any candidate must keep these frozen controls and all original public read/native/store/save/CAS bodies, first-match semantics, input/output bytes and zero-write behavior. Native engine persistence, permissions, cold reopening, multiple clients, actual mounted UI and release acceptance remain separate.

## Native baseline qualification — 2026-12-04

Frozen source `5982115e5489c457edcb5ffcadfc5007afdd2b1b` passed all four new methods on the original full PinkhaKit package. The actual run finished at **22:36:27 UTC**, with **226 input files unchanged**, original production Sources tree `ed3e3ce9fcac6796c9547c28d0a8c72b402b2fc2`, and a normally resolved, clean TorahInspectorKit dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`. The original Package.swift and Package.resolved were unchanged. Only this new class was selected, with `--jobs 1`.

This is a separate Mac1 toolchain: Apple Swift **6.4 (swiftlang-6.4.0.34.1, clang-2100.3.34.1)**, target arm64-apple-macosx27.0.0, macOS **27.0** SDK, Xcode **27.0**. It is not the historical Mac2 Swift 6.4.2 graph.

| Original basket rows / canonical rows | Metadata UTF8 bytes | Three original-read samples (seconds) | Median (seconds) |
| --- | ---: | --- | ---: |
| 512 / 512 | 82,345 | 0.037440125, 0.037165917, 0.038177042 | 0.037440125 |
| 2,048 / 2,048 | 330,689 | 0.575410875, 0.610342833, 0.613923083 | 0.610342833 |

Four times as many rows produced a measured median ratio of **16.30183748** in this bounded debug component run. Together with the repeated linear lookup in the source, this supports investigating the private projection. It does not establish shipping-device latency, native metadata capacity or a backend bottleneck.

Each sample of a given size produced the same exact encoded-output digest:

- 512: `0b2f6f46bdf2fa78667871c34445c98eaa54f637e4e2b9e8ef19907bc4df9b03`.
- 2,048: `f75104b97421f95c944e6f367af138cf08df5b5c6c6d9fd4fc4c11e33a55ab29`.

All four controls passed, including first-match Unicode equivalence, duplicate/missing/repeated row behavior, invalid-first versus unused-invalid association handling, metadata error ordering and zero writes. No source or test was edited after freezing this baseline.

### Admission history and custody

The earlier Mac2 process-read timeout and later foreign-compiler refusal remain separate NOT_RUN receipts. The first isolated Mac1 attempt also stopped before SwiftPM resolution or compilation because an unsigned UID parser refused platform output. Its assertion ran before saving that UID stdout, so the exact original offending row is unknown. A later independent read captured one valid signed UID `-2`; the revised runner accepts strict signed decimal integers and saves UID stdout before validation. Nonnumeric/malformed controls remain rejected. No resource limit was relaxed.

The successful runner `f11564bd256730d2a2b06e977ec2a204b0b59a1ee7911138f27527860a425d7e` performed fresh full-command process checks for 17 compiler/build names before normal dependency resolution and test dispatch. All three admission observations contained zero matching foreign jobs, 48% free memory, approximately 33.9 GB free disk, 1,054–1,057 system process slots and 779 per-user slots. The frozen thresholds were 10 GiB disk, 20% free memory and 200 remaining process slots. These are the actual lease observations, not a general assertion that the host stays idle.

Closed evidence was independently read back on Mac1 and GCP; private logs and process snapshots are not published in this repository:

- Native input manifest: `7b614ee2318384f8a65e6ee2fb78ec230deda8d408214d0bbe64d9d9703ec9a0` (226 inputs).
- Native result: `dfa366c3ac7c1420b47a4d95988b2b1182e151fee6d8777a578b0a77941a26a1`.
- Closed packet: `ca5b6002debf98b941671c4dd443abc0b832523b143a95691e7ab9d771d600a6`, 169,165 bytes, 19 regular members / 18 indexed files.
- Manifest: `e46d57e71a4168a63b0b9702a79a8ae9821d4e973bc047da2e0f0239a49c6147`.
- Independent Mac1 readback: `c3834de1975668111af78d0e5d2c435a2cca80a1349bec6f5df3c722c54183c6`.
- Independent GCP readback: `6f8e6a53afd310973beead8347804e7183d4335031fb69d04938847a0ee2ea24`.

**Baseline only at this qualification cutoff.** Production optimization had not been applied. Native persistence, actual owners, permissions, cold reopening, mounted editor performance and release acceptance remain open.

## Private projection candidate — source only

After review of the original baseline, the isolated candidate based on `07f1cd76c805a7482b18d45f4fad55bb93262dc5` changes only the private `sources(_:canonical:)` body in `PinkhaResearchRepository.swift` and this report. No caller, store, owner, metadata, save or CAS body changes.

The helper creates one local dictionary containing the first canonical item for each original Swift `String` key, then projects stored entries in their original order. This deliberately preserves Swift canonical Unicode equivalence from the previous `first(where:)` predicate; it does not change identity to UTF8 byte equality. Duplicate canonical values keep the first value. Missing IDs are omitted, repeated stored captures remain repeated, and the original `PinkhaCollectedSource` initializer still validates only a matched item at that stored position. A later duplicate or unrelated invalid canonical item is never eagerly validated. Empty stored/canonical arrays return immediately inside the private helper; the public method's metadata decoding and canonical read order remain unchanged.

This helper is also used by `collect()` to read existing captures before its original mutation sequence. Its entire caller, writable-metadata validation, canonical context creation, native store/CAS implementation and all write boundaries are byte-identical. Inverting the one helper replacement reconstructs the complete original Repository SHA256 `055f72960e8e4250f3f528db66eb8c0443754dd9fc2c8df1946ad05d54b157ef`.

The four baseline tests remain exactly SHA256 `df3fb0036d22e5fb3c89e26381fd8080da337d6f962ad03bd62349b56e26d828`; the original capture and all other source/test bytes remain unchanged. A separate candidate run must use these same controls, normal debug settings, original dependency and exact output digests. **Candidate native execution is NOT_RUN at this source cutoff.** The earlier baseline result remains historical evidence; it is not a candidate performance or whole-product claim.
