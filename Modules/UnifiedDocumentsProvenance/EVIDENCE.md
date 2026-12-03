# Provenance carrier qualification — 2026-12-01

## Immutable source and result

- Optional package/product/module UnifiedDocumentsProvenance, contract0.1.0.
- Production source8377bd61ec7ff6b6a4de17d7447951fd8f239b25.
- Qualified source94483ba958aab003724a68d997f48e89f4dd3759.
- Original SDK0.1.2 dependency c526fd1154cda126d0022ce0da8706716d43b16e.
- Only new package files: no consumer, engine/runtime/session, original ledger,
  or core SDK production modifications.

Scaleway Mac Xcode27.0/27A266a, Swift6.4. First source8377 compiled successfully
but all six tests stopped constructing a synthetic snapshot lacking the original
required native block _ver. No assertion reached the carrier. Source94483 adds
only that missing fixture precondition. The six cases then passed once:
**6 tests, 0 failures, 0.107 seconds**. The iOS library compile subsequently passed
for arm64-apple-ios18.0-simulator using iPhoneSimulator27.0.sdk.

| New focused case | What it verifies |
| --- | --- |
| Exact envelope | Hebrew, decomposed Unicode, unknown fields and JSON integer above 2^53 remain exact opaque bytes; carrier remains unselected. |
| Parser witness mismatch | Original payload/scope/operation mismatch refuses before native dispatch. |
| Lost asset ACK | Exact original CAS, operation UUID and envelope survive persisted intent/reconciliation despite later native revision. |
| Post-readback revocation | Verified carrier stays unselected for original ledger review. |
| Scope/consent/capability refusal | Foreign scope, absent explicit server-readable consent or missing native support cannot dispatch. |
| Changed readback | Different returned bytes cannot produce successful carrier or advance post-readback authority. |

The backend and original-authority fixtures prove component gates. They do not
claim real Otzaria parser, Annotation Exchange ledger, current source witness,
rights-provider or three-app integration. PRO-03 supplies and qualifies those
original callbacks. Witness values are trusted host results, not imported DTO
authority or cryptographic proof.

Accepted genuine SDK hosted R12 already exercises the unchanged original managed
asset route on native d5279d963e2ae43d554956981fd7e484e19bdfe4: valid PDF, exact
bytes, same native object and reopen. This carrier borrows that service and its
protected journal. No new native route/runtime or duplicate hosted test was
needed. No accepted SDK, original Notebook49, Expo or native engine cohort reran.

## Commands and dependency custody

Completed runner PID1300 used these argument vectors from the isolated workspace:

    xcrun swift test --package-path Modules/UnifiedDocumentsProvenance
      --scratch-path .build-sdk --jobs 4 --force-resolved-versions
      --filter AnnotationEnvelopeCarrierTests

    xcrun swift build --package-path Modules/UnifiedDocumentsProvenance
      --scratch-path .build-ios-sdk --jobs 4 --force-resolved-versions
      --triple arm64-apple-ios18.0-simulator
      --sdk /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.0.sdk

Both exited0. Actual post-build Package.resolved is byte-identical to Git:
SHA-256 e8b31fc102e9db604e29d4e3b9cf580d2ce200e2b46a9a4d92f666e73b9b34f7.
Pins remain swift-crypto3.12.3 e8d6eba1fef23ae5b359c46b03f7d94be2f41fed,
swift-asn1 1.7.6 811e7af3a1829600a9bc34e03ff70d2e849c28c7, and
TorahInspectorKit 6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de.

## Retained evidence

Google: /mnt/development/projects/evidence/pro02-unified-documents-sdk-20261201/.
Mac: /Users/m1/builds/pro02-unified-documents-sdk-20261201/.

| Exact source archive | Bytes | SHA-256 |
| --- | ---: | --- |
| apple-provenance-8377bd61ec7f.tar.gz | 1,108,023 | 142918d76efbf3fa1ae230dbbe5c4f5f2a6aa236ab7a2518894bab790a9040a7 |
| apple-provenance-94483ba958aa.tar.gz | 1,108,020 | 5ad8ef1d6e37a794c0d2d798a59a1e2dfacdfecfc6e5e75c9a900f3f14fe93a6 |

| Evidence | SHA-256 |
| --- | --- |
| provenance-010-tests.log (initial fixture failure) | 2b81136578b2bd60c5b1d17f57530eb9375add02bc655296cc9cd06bb1472040 |
| provenance-010-final-tests.log | ed16dc5e119f68c09a405f89e0d309dac98c6d8d1fd9df600cd57757cf1d9ad7 |
| provenance-010-final-tests-result.json | 4e837e17e3f0a11265197945bf8bc3dfc2c201da14c3fb297cd17cc753bfe48a |
| provenance-010-ios-build.log | 0a5361a247996808e52a600c6489d029b21aa6fd553613e739407ebc6de73328 |
| provenance-010-ios-build-result.json | 617242ea4de947e9cb92851db3c667f80027e051abd053fb104127ff672c0513 |
| source-provenance-final-receipt.json | f9758ba80dee9d93ac3d6482ebd256cf8f2b55246cb517938051daecde35a3c7 |

Initial and accepted logs/results/source receipts were copied Mac→Google and
hash-verified. The closed 20-member container
sdk012-provenance010-evidence-94483ba9-20261201.tar.gz is **3,710,681 bytes**,
SHA-256 9ef093932536ae8e185c829d2689bd234f98ac3d4c756be69978a60445fb0f39.
It includes exact sources, receipts, member hashes and genuine SDK R11/R12 logs.
Identical complete copies were verified on Google and Mac. The previous encrypted
archive shared Drive quota failure remains recorded; no new upload, restore or
source cleanup is claimed.

## Remaining integration boundaries

No default original-source authority, latest-carrier index, selected-source
mutation, canonicalRef synthesis, semantic navigation or real PRO-03 callback is
advertised. Historical envelope richBody never replaces current native blocks.

Reader-only Space membership is not qualified: accepted native signed identity
requires writer access. No remote-peer ACK, canonical native-response hash or
transferable local CAS is claimed; _addSeq can differ for one signed change.
Reconciliation retains the entire exact original intention in the original host
ledger/outbox. It never refreshes CAS, changes operation UUID, infers ACK from
equal current bytes or reconstructs a lost ledger from asset listing.
