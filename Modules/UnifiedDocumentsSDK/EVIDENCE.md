# SDK verification and handoff — 2026-12-01

## Source and ownership

- Contract: `itorah-unified-documents`, version `0.1.0`.
- Experimental branch: `experiment/pro02-unified-documents-sdk-20261201`.
- Final implementation: `5f086ca2b389dacfb3ddafbe361c0c41b74e95ee`.
- Complete implementation base: `c3e06ddc091477f3fccbee816497db61d5d67280`.
- Native Host adjunct supplied by PRO-02 root:
  `b6b556441ab3bc6dd4a4201c0606c96fcdd10e1f`, cherry-picked as `f6700681`.
- Original source base: `c94c5db54b8582e91c681d555d23ba899fbb2921`.
- Owner/run: `PRO-02 / pro02-unified-sdk / pro02-sdk-c7a2138d60794835917affecaa5d97ea`.

Changed production scope: the new UnifiedDocumentsSDK package, one new
AnyManagedDocumentOutbox Host file, and additive managed-kind/state handling in
the original AnyStructuralIntentJournal. Existing structural entry formats,
file custody, hash chain, native storage and owner/session construction remain.
The Host lifecycle adjunct is the parent's separately owned single-file change.

No Notebook/Otzaria consumer file, release branch, runtime binary, credential,
ACL policy or system permission was changed by this component work.

## Apple results

Host: Scaleway Mac, Xcode **27.0 / 27A266a**, Swift **6.4**
(`swiftlang-6.4.0.34.1`), arm64 macOS 27 host.
Library minimums remain macOS 14 / iOS 18.

| Gate | Source | Result |
| --- | --- | --- |
| New SDK macOS component cohort | c3e06ddc | 20 distinct tests passed, 0 failures. Includes 13 adapter/projection/observation tests and 7 real Darwin journal/queue tests. |
| ACK/conflict diagnostic correction | 5f086ca2 | Only the 2 affected conflict/reopen tests requalified, 0 failures. These are part of the 20, not 2 additional distinct cases. |
| macOS package/test compilation | c3e06ddc and final 5f086ca2 delta | Passed. |
| iOS Simulator library compilation | c3e06ddc and final 5f086ca2 | Passed for `arm64-apple-ios18.0-simulator`, using iPhoneSimulator27.0.sdk. |
| Original Notebook 49 tests | Unchanged accepted source | Reused existing evidence; not rerun here. |
| Native Go engine/HTTP/network peers | Separate root-owned qualification | Not claimed by these fixtures. |
| Full mounted apps / physical iOS / distribution | PRO-03 integration acceptance | Not claimed by package compilation. |

The final correction ensures local conflict diagnostics are never exposed as an
optional native ACK. Conflict state and original complete snapshot remain durable.

The fixture backend is explicitly named and documented in the tests. It verifies
consumer boundaries, not native signatures, actual ACL mechanics or peer sync.
The outbox tests use the **actual** original Darwin protected journal and reopen
its files after releasing all journal owners. This is cold file reopen within
the test process; it is not a claim of a separate app process or physical-device
data protection acceptance.

### New assertions

The 20 cases cover signed-root identity mapping; foreign owner and stale
generation refusal; exact Hebrew/Unicode and opaque payload preservation;
unsupported subtree refusal; one-field CAS writes; metadata conflict without
dispatch; capability gating; metadata/tags/trash/restore contract mapping;
native query filter/generation cursor binding including empty pages; opaque
history; Notebook projection/opaqueState roundtrip; local commit events;
native polling metadata refresh and revocation; shared structural/managed
unresolved-operation ownership; original draft/attempt/receipt cold reopen;
offline pre-dispatch reconnect; lost legacy ACK without equal-text success;
signed-history reconciliation using the original CAS after restart while a later
edit is preserved; original raw conflict state; and no attempted-to-captured reset.

### Commands

Workspace:
`/Users/m1/builds/pro02-unified-documents-sdk-20261201`.

The final macOS cohort command used:

```sh
xcrun swift test --package-path Modules/UnifiedDocumentsSDK \
  --scratch-path .build-sdk --jobs 4 --force-resolved-versions \
  --filter 'UnifiedDocumentsSDKTests|ManagedDocumentsOfflineQueueTests'
```

After the final isolated ACK classification change, only
`testConflictKeepsOriginalRawSnapshotForExplicitHostRebase` and
`testOriginalProtectedJournalRetainsExactAttemptAndReceiptAcrossColdOpen`
were rerun.

The iOS component compile used:

```sh
xcrun swift build --package-path Modules/UnifiedDocumentsSDK \
  --scratch-path .build-ios-sdk --jobs 4 --force-resolved-versions \
  --triple arm64-apple-ios18.0-simulator \
  --sdk /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.0.sdk
```

This is a SwiftPM library, without an Xcode app project, signing or Simulator
launch. The existing mac-storage supervisor status/plan was checked before
staging; dedicated SwiftPM scratch paths were used because the managed build
wrapper wraps xcodebuild app actions. Source roots and mutable compiler outputs
were isolated. Download caches were reused. No Expo/UI build was duplicated.

## Reproducibility and retained evidence

The package includes the actual resolved dependency graph:

- swift-crypto 3.12.3: `e8d6eba1fef23ae5b359c46b03f7d94be2f41fed`.
- swift-asn1 1.7.6: `811e7af3a1829600a9bc34e03ff70d2e849c28c7`.
- TorahInspectorKit: `6da2de8fdc8eb8961f7b331d5ffbb3cf2737b5de`.

Both exact source archives were produced by `git archive`, containing the SDK
and its four original local module dependencies:

| Source archive | Bytes | SHA-256 |
| --- | ---: | --- |
| apple-sdk-c3e06ddc0914.tar.gz | 1,087,522 | 21a0c3897abd865bea0c31ac2ba9a132e9f5ade70405d0d2679aeee89e8b2c36 |
| apple-sdk-5f086ca2b389.tar.gz | 1,087,601 | 9010abcf708c12109db8567231bd067a5b6ec85ec07f65524d6dd6b9be2ab108 |

Google evidence:
`/mnt/development/projects/evidence/pro02-unified-documents-sdk-20261201/`.
The `apple/` directory retains original logs, command/result JSON, source
receipts, toolchain text and a SHA-256 file manifest.

Selected log hashes:

| Log | SHA-256 |
| --- | --- |
| sdk-test-final.log | 278904257dbe54deb0bb146ea80d0679b712853df65864266ca88a3d3a9b1704 |
| sdk-ack-delta-tests.log | 33879924df569cb671a99ab3d9d4bd2c4110a968f6cf4a9c6ec1638b70b6dac1 |
| sdk-ios-final-build.log | 33d8dd9a59afafdd0c66cd4d4adf379ca2e9bcad04472be7a1cc06ac2c5d12f1 |

Closed evidence container:
`sdk-evidence-5f086ca2-20261201.tar.gz`, **2,181,045 bytes**,
SHA-256 **a3ec2f9a323c3aa86919875f63ecb7af1e4541e5ea16dac01b4185b1fda9f2b9**.
It contains both exact source archives and the complete final/delta Apple receipts.

Encrypted archive destination:
`dev_archive_crypt:evidence/anytype/pro02-unified-documents-sdk-5f086ca2/sdk-evidence-5f086ca2-20261201.tar.gz`.

Two authorized archive-object uploads, separated by a quota window, failed with Google Drive 403
`RATE_LIMIT_EXCEEDED` for the shared client project's Queries/minute quota.
A configured/ready archive status did not establish successful upload.
Local copies remain retained and hashed; no source/artifact cleanup is inferred
from these failed transfers. Upload exit code was 2 on both attempts; a remote
restore proof was therefore not run. Both failure receipts/logs and the identical
closed evidence container are retained on Google and Mac. No further retry loop
or credential/configuration change was attempted.

## Explicit integration limits

- The native mutation/history/query server changes must be delivered and accepted
  separately by the native owner before their capability bits are enabled.
- The SDK advertises historical native ACKs accurately; it emits no remote-peer ACK.
- Original owner-delivered JSON is retained. Existing AnyJSON transport has
  already decoded/re-encoded it, so this is not original HTTP wire-byte identity.
  Opaque Hanlin/Annotation payload Data remains exact; unknown native JSON is
  never round-tripped into an object replacement.
- The original journal has a 32 MiB / 4,096 appended-record bound; a managed
  encoded intention is limited to 384 KiB. Capacity failure is explicit.
  Unresolved intentions are not silently evicted or stored in another database.
- Native title and source writes are separate operations; consumers must handle
  partial outcomes. No atomic cross-dataset save is claimed.
- Native document observation is bounded opt-in polling, not a new sync engine.
- Native rich editor UI, Annotation Exchange consumer changes, managed identity,
  real device/network/three-app acceptance and release integration remain with
  their designated PRO-02 parent / PRO-01 / PRO-03 owners.


## 0.1.1 public consumer and typed reconciliation delta

Qualified source: `7a678a10ca6afa3b384d804ad9ab2c9a5cff7c7d`.
On the same Scaleway Mac toolchain and isolated package workspace, compilation
and **7 focused tests passed**: 5 new distinct tests and 2 affected existing
uncertain-write queue tests. The remaining accepted 0.1.0 cohorts were reused.

The new `UnifiedDocumentsSDKPublicAPITests` is a separate SwiftPM test module
with ordinary `import UnifiedDocumentsSDK` only. Its construction/injection
test exercises the seven public value initializers, rather than relying on
`@testable` visibility. New production-boundary cases verify:

- Typed reconciliation after lost ACK/restart retains the exact original
  operation ID, engine timestamp, native CAS and requested text.
- Missing signed evidence remains unresolved even when another operation has
  produced equal current text; reconciliation dispatches no write.
- A legacy runtime returns the typed unsupported capability without a mutation.
- A public raw edit initializer cannot bypass production text bounds.

The two affected queue cases requalify legacy unknown-write non-replay and
signed original-CAS reconciliation. Current content after reconciliation is
separate from the historical receipt and may include a later writer. These
cases use the adapter transport fixture and original protected journal; they
are not a substitute for the genuine hosted native test, whose revised source
uses `reconcileTextEdit` and belongs to the single Apple runtime owner.

The exact dependency lockfile and all dependency SHAs remained unchanged under
`--force-resolved-versions`. The 0.1.1 iOS/native hosted compile and execution
are recorded separately by the Apple owner; this section claims the macOS
package compile and focused tests only.

Exact five-module source archive:
`apple-sdk-7a678a10ca6a.tar.gz`, 1,093,617 bytes,
SHA-256 `06bd7f01f749c3356793ceb0a72a5e0d1c6fd9c591fa0eb49784125f290161ef`.
The original log, command/result JSON and source receipt are retained on Google
and Mac, alongside the archive.

| Evidence | SHA-256 |
| --- | --- |
| sdk-public-api-011-tests.log | 19f35266230f435ec6771e060d19c29071376cbabedf3c3045ace4d54b561b7d |
| sdk-public-api-011-tests-result.json | 75953099e91a02e7a6e72a2ba1c66732f3d5756222775ec6b527959ef0645fab |
| source-public-api-receipt.json | 261172f0b56e13033ac22165ab15c2985599f4477b20abb06d22e2825c7665fb |

The encrypted archive service remains blocked by the already recorded shared
Drive quota; the new evidence is retained locally on both authorized hosts.
No further upload loop, cleanup or remote-restore claim was made.
