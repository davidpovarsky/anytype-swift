# Explicit V3 Associated Domains profile verifier

## Result and scope

This change fixes the profile allowlist comparison for one observed Apple representation: a scalar `"*"` for `com.apple.developer.associated-domains` paired with a concrete signed array. It is selected explicitly by the V3 Release controller. The historical `release_contracts.py`, the historical controller and all prior receipts remain unchanged.

**Release remains blocked.** A fresh read of all four installed profiles at **2026-12-13 19:53:27 UTC** executed the selected verifier bytes. Three extensions passed. Main failed because `com.apple.developer.networking.multicast` is absent. The resulting qualification has `passed: false`; this change does not activate Release, create a CI run, remove an entitlement or qualify the Debug application for Release.

Source base: `22c813f3b184a5b2cca2ba737a09449b500e06ff`, whose parent is the accepted App source `c821f0c60a640cb2f6e8771919edcc700461caa9`. The new branch contains only Release tooling and this evidence directory. It does not import UI tooling ancestry into the Archive application source.

## Evidence for the comparison

Apple describes profile entitlements as an allowlist separate from the app's signed entitlements. TN2415 explains that wildcard profile values need not textually match the values selected for the signed application. The Associated Domains entitlement is an array of strings. These documents provide the general model; they are not presented as a normative example of this precise scalar-to-array serialization.

- [TN3125 — Inside Code Signing: Provisioning Profiles](https://developer.apple.com/documentation/technotes/tn3125-inside-code-signing-provisioning-profiles)
- [TN2415 — Entitlements Troubleshooting](https://developer.apple.com/library/archive/technotes/tn2415/)
- [Associated Domains entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.associated-domains)

The specific representation was recovered from the project's original R107 release and then read physically again. The existing Apple validation and upload receipts are retained as original bytes. A new read hashed the entire original IPA, streamed its Mach-O and embedded-profile members without extracting them, compared those members with the physical extracted files and original receipt, decoded the existing CMS, and read the existing binary's signed entitlements. No signing, Archive, export, profile mutation or bundle repair was performed.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Whole R107 `Anytype.ipa` | 470283397 | `ed8924e44b1a34f7e1fe520acab2cbf7a69ebafffdcf7a3ce04a6411b272cb35` |
| Main Mach-O, physical file and IPA member | 149496368 | `90b8ad8d3787d93bf8d8154dbea80265d0066c9dd2f7d99bd1a92d73b4afce11` |
| Main embedded CMS, physical file and IPA member | 12959 | `5a10c348ff0cde6927f5f9ca0bca419422a63e45fe3e1d6fa5819da8bbae4b55` |
| Signed-entitlements output, also equal to the original stored plist | 838 | `2423fd165950ad97b4dfc57dfb41e14bc78061e07e37310b90d27e7c7517ed5a` |
| New paired physical-read receipt | 8618 | `d679585f126d687adfb3b4e8c9f01c733049b37ec8f9e1b6b4f9b7f2f50674c4` |
| Original release-binary receipt | 4256 | `f43099914486fa3fe46ec9e52884e681c2aa75dbaa7959cf43dda3a0c90dd5df` |

The decoded profile grants this key as the scalar `"*"`. The exact signed array is:

```json
[
  "applinks:invite-stage.any.coop",
  "applinks:invite.any.coop"
]
```

The unchanged original generic matcher returns false for that pair because the types differ. The new key-aware matcher accepts the allowlist representation while the original equality check still requires the complete signed entitlement dictionary to equal the reviewed expected dictionary.

### Preserved adverse observations

The current `codesign --verify --deep --strict --verbose=4` check of the old extracted R107 bundle returned **exit 1**, reporting a missing or invalid sealed resource. Its result is retained in the paired-read receipt as `extractedBundleSignatureVerified: false`. The first read, which stopped on that failure, remains separately retained in the canonical evidence directory. The second read recorded the failure and continued with non-mutating display and byte comparisons; it did not turn the failure into a signature PASS.

The whole IPA still matches the original release receipt, and the two specific members match both the original receipt and physical files. This is evidence for the serialized entitlement pair, not a fresh integrity qualification of the whole extracted bundle. The historical R107 build also disabled local peer discovery and did not sign the Multicast capability. Neither that older build nor its Apple `VALID` status qualifies the current full-product Release.

## Narrow code change and explicit selection

`v3_release_contracts.py` contains the complete original contracts source with only two provenance constants, a key-aware helper and two changed grant-comparison calls:

1. `profile_check` checks each required capability through `permits_entitlement`.
2. `entitlement_check` checks each signed capability against the embedded profile through the same helper.

The helper permits the type transition only when the key is exactly `com.apple.developer.associated-domains`, the grant is exactly the scalar `"*"`, and the requested value is a nonempty list of nonempty strings accepted by the original string matcher. A wildcard in the signed claim, malformed list, non-wildcard scalar grant or another key receives no new permission. The generic `permits`, exact signed-entitlement equality, original two applinks, Multicast, push, groups, communication entitlement, Team, Bundle IDs, certificate and profile validity requirements are unchanged.

The V3 request now contains an explicit `profileVerifier` selector with the selected contracts path, byte count and hash, the selector kind and original-parent hash. Its complete value is included in `v3Context`, which both unchanged Archive and ASC binding functions hash. `run_v3_owner_release.py` requires the selected physical file beside itself and verifies its bytes and parent identity before loading it. It records the original and selected source files separately. No historical global module or caller is edited.

The original `ready_request` guard still runs before output creation or child execution. The inactive template keeps `ready: false`.

| Source | Bytes | SHA-256 |
|---|---:|---|
| Historical `release_contracts.py` — unchanged | 41331 | `73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59` |
| Explicit `v3_release_contracts.py` | 42225 | `63bbaa81f86fa5e67e16c552859b06fc1ecbbf46a7c9caafdebca3a9f90219b5` |
| `v3_release_mode.py` | 48802 | `e011ac390bfecce809ea520d0a3ab1b8ecc229426afee0a3e6a648c168fb6a03` |
| `run_v3_owner_release.py` | 15429 | `0eaff96d39d2b06ab871b96e74ce8aa3126ccc99ec0f1315faf85ab0cad3deed` |
| Inactive V3 request | 10899 | `67687251689cb82cd333c1ee6a99abac7b02781de0909e1dd24674d1a3c61bb9` |

## Current profile qualification with truthful verifier identity

The successor accepts only `pinkha-v3-current-apple-profile-qualification-v2` with matching top-level and per-target `profileVerifier` identities, `PASS_V3_PROFILE_CHECK` target statuses and `profileCheck` results. The local owner-proof sidecar is likewise version 2. A historical `originalProfileCheckSHA256: 73ba…` receipt cannot be relabelled as an execution of the new verifier.

The new actual read used the existing pinned SSH route as normal user `m1` on Mac2. The exact 42225-byte selected contracts source was supplied in the request on standard input and compiled in memory. The collector source and request were saved with their hashes before SSH execution. It read the four exact installed CMS paths, checked each file reference before and after decoding, executed `profile_check`, checked the existing signing identity, and checked App HEAD and the original contracts bytes before and after. It wrote no Mac files and exported no CMS, certificate, private key or environment payload. The caller saved the raw JSON bytes before parsing them.

| Target | Actual result | Denied required keys |
|---|---|---|
| Anytype | `FAIL_V3_PROFILE_CHECK` | `com.apple.developer.networking.multicast` |
| AnytypeShareExtension | `PASS_V3_PROFILE_CHECK` | None |
| AnytypeNotificationServiceExtension | `PASS_V3_PROFILE_CHECK` | None |
| AnytypeWidgetExtension | `PASS_V3_PROFILE_CHECK` | None |

The signing identity was present. The collector exited 0 and used 26476544 bytes maximum RSS; this exit means the observation completed, not that the profiles qualified. The overall qualification is **false**.

The raw qualification JSON retains the collector's extra final newline. Git's whitespace check reports that single new blank line at EOF; it is preserved to keep the actual receipt byte-identical. The separately checked executable source and documentation have no whitespace errors.

| Observation | Bytes | SHA-256 |
|---|---:|---|
| Actual v2 profile qualification, 19:53:27 UTC | 14976 | `f498f817a9a1e97edbe13c1f5d131edd3f2ff94ca8a29fd46d656ac10ef7e318` |
| Pinned SSH read receipt | 1320 | `ea035f9c0d555aff1b1c9de03b28b2e95c1153a93f7dd4f1ce401b56648de8b2` |
| Exact collector source | 5183 | `b807468bf7ada91c06923e29250655aa57f23e27d842370627771d382c80e23a` |
| Original v1 qualification, retained unchanged | 8445 | `c50edbd821762646278c82cecb5710207a55e09c56f85b4efe77e78246f44ed0` |

Canonical raw research and read inputs are retained at `/mnt/development/projects/pinkha-v3-ayala-associated-domains-49d39a71/`, protected by an owner retention marker. The v2 request and collector are under `current-profile-v2/`; its input is 59089 bytes, SHA-256 `35816ad69488513f32755473f8172fa8a22c958d7466508eb5974b5cd4fd462b`. The raw receipts copied into this directory remain byte-identical to their canonical originals.

## Validation and peer review

Eight new source controls passed. They reproduce the original scalar/array mismatch from the actual preserved evidence, check that all old contract bodies are identical except the two calls, exercise denied malformed and unrelated-key cases, retain the real missing-Multicast failure, test explicit source selection, reject historical or relabelled proof, and ensure both original phase hashes bind the verifier selection.

Five affected existing V3 controls passed with their test bodies unchanged: semantic binding, context mirror completeness, memory-budget binding, inactive CLI refusal and failed-CMS rejection. Their prior source file remains byte-identical. Captured output from these completed local runs is in `evidence/source-controls-result.json`; these are source controls, not native or Apple acceptance tests.

To run the eight new controls from a complete checkout:

```sh
python3 -B Tools/OwnerRelease/tests/test_v3_profile_grants.py --original-source "$PWD"
```

Noga read the complete matcher and its two call changes against the original source, then separately reviewed the selector, source pins, v2 proof schema and CLI binding. Both reviews were **SOURCE_CLEAR** within those scopes. They do not assert profile, IPA, signing, Archive or product acceptance.

## Remaining acceptance conditions

Current App and UI acceptance, the current full-product local-discovery path, an actual Main profile granting every required capability, reviewed source followers, fresh four-profile preflight, original Release resolve/device/profile checks, Archive/export/IPA verification and ASC delivery remain required. None of those conditions is removed by this change. The actual v2 negative proof must continue to block Release until the physical Apple grant and the other original prerequisites exist.
