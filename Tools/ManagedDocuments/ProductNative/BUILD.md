# Explicit combined managed-document build packet

## Frozen source and scope

This isolated successor uses `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1` and `Dependencies/ManagedMiddleware/Lib.xcframework`. Its one-Go ABI selector is unchanged, but its exact full source identity differs from the earlier 4e/ece2 candidate. The runtime profile rejects the earlier binary. Original production middleware and the separately frozen standalone candidate remain separate.

| Input | Exact authority |
| --- | --- |
| Combined native snapshot | `8c5a92182101e265f0eac37c8737a4f0d92d3538` |
| Combined native tree | `cdaacf594e7f8b6de5359025f84c0b366f46d875` |
| Complete source manifest | `d17898cb6e5c5e88b82d96982a806c9958f643898221d34f5bb13204e25bb852` |
| Complete source closure | 5,158 regular files; 92,999,769 bytes; exact per-file mode/size/SHA-256 |
| Logical creation contract | `pinkha-managed-document-creation-v2`; creation 2, logical identity 1, existing-intent resume 1 |
| Discovery predecessor | `4e0814942a5cf3086b1a0a3338f7f967668d7358`; 5,146-file manifest `ece2c7c6ceb309733d8338133b45fec50ea2871bfaea7adcb18e80315e5e6cf1` |
| Restored combined predecessor | 5,133 files; full manifest `49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35` |
| Managed native guard predecessor | `3a4260db3df653bfc29689ce3ae50d6e1d2abdf9` |
| Retained Mac base | 4,930 files; full manifest `e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07` |
| Already transferred base delta | 2,589,436 bytes; `97a7daaf4a4943106dcf0c293769c1391e25c7bdc559a5cc41b398b241f26836` |
| Final logical-creation overlay | 352,559 bytes; `a9f55e3e148e0a30694f4fe366e76765716310683ad1399c49a33c122803fc67` |
| Composition | 481 base-delta bodies, then 16 logical-creation changed paths; no removed source |
| Qualified MVS | 764 modules including the four original main modules; `qualified-mvs.json` SHA `a2c518a3053d2c27ba77d9bcd792d27dcc8eb7621dac20c1e2e260c9da630be9` |
| Qualified workspace checksums | `161b3540da802c569e9a71805c179abebe2e258c9e93f5ba46dadd643c666023` |
| Compatible frozen Notebook consumer | `9ee9e3274ca9785a65a4ad5bea52889a9a69a58d`, tree `19e20ed099c9f831b5c1edae0256ef6652217bda` |

The four `sourcePins` identify the owned aggregate Git snapshot and its explicitly mapped subdirectories. Historical upstream pins are provenance, not substitutes for the complete file inventory. The published Pinkha controller commit/tree must be supplied by its publication receipt; the native build owner verifies that exact checkout before passing `--controller-sha`. The builder records the argument and its own script hash but cannot establish the remote Git provenance by itself.

Source reconstruction, native signed-storage and HTTP qualification, and the final two-delta materialization rehearsal passed on Google. The successor's Swift compilation, combined Apple artifact, mounted application and two-app acceptance are **not yet passed**.

## Qualification already performed on Google

The current source was recovered without guessing or regenerating missing bodies. The final materializer verified all 4,930 retained files, every one of the 5,146 intermediate bodies, both exact compressed packets, and all 5,158 final bodies, sizes and modes. It wrote a fresh private tree without symlinks or hardlinks and left the retained base unchanged. Rehearsal log SHA: `e704770450a0e431799a1d6e5f2fb204f1055dd87d61776f5dd311454774a9e3`.

Actual module selection qualified all 764 modules against the original declarations and checksum authority. Actual graph SHA: `0665c15b6abba7689fe37b404be8031740c07e7b1a3c3feed89dbbdc15403dc9`. Original go.mod, go.sum and go.work bodies remain byte-identical to the manifest. Heart and Sync source bodies are unchanged by this increment.

Final native qualification receipt SHA: `6374db8f32961a45ea47bd03e898bf2229cecce81654c59f5e2e474151a071e3`.

| Evidence | Observed scope |
| --- | --- |
| Direct native tests, log `ef3f6bfcff127515b8c642ec3d379125271d7fcbe8bd3796a408d0ff3f4139c7` | Six groups plus five subcases exercise actual signed storage: lost bootstrap/paragraph ACK, byte-identical retry, later edit/deletion, revoked or advanced ACL, cancellation, tombstone/obsolete parent, and failed durable journal checkpoint before append. |
| Native HTTP, log `5209292efc266aa73737f04cba1a7e97e57fa1df79f9e14ee921219a222f3d70` | Real SDK/HTTP, dropped successful create response, metadata-only UUID recovery, six concurrent same-ID creates, changed-input refusal, SDK close/reopen, stale run, later edits and deleted outcomes; existing bound-v1 regression also passed. |
| Explicit-resume HTTP, log `cb997da199dbe14887190b340f4850738612a84ed6e0ffafdcc26c87fb0652be` | Missing native intent returns 409 and stays absent; exact historical result and conflicting input handled; no resurrection; existing bound-v1 regression passed. |
| Cross-language fingerprint vectors, log `b1072736a53e93fd5501076b291621e364cda18a1b3a912877dea1e077ded040` | Native SHA-256 agrees with the frozen raw UTF-8 length-prefix vectors; canonically equivalent Unicode sequences remain distinct inputs. Swift execution remains pending. |

The six direct native tests were accepted on 0b6a9972; their complete native object, journal and guard sources are byte-identical in final 8c5a9218. The affected explicit-resume HTTP test was rerun on the final source. Initial compiler/refusal logs are retained; failures are not recast as passes. These are native and component results, not Apple or two-product UI evidence.

## Authorized native owner sequence

Use a fresh isolated build root and the final reviewed, published controller commit. This packet does not authorize an existing personal runtime or a production framework replacement.

1. Verify the exact controller checkout/tree and both packet hashes. The base packet was already privately staged under the existing managed-native build root. The new logical overlay must be transferred and independently hash-verified before materialization.
2. Create a new private root such as `/Users/m1/builds/notebook-managed-unified-d17898cb-20261201`.
3. Materialize from the retained read-only source:

```sh
python3 Tools/ManagedDocuments/ProductNative/materialize_source.py \
  --base /Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-simulator/source \
  --delta /Users/m1/builds/notebook-managed-native-6cf85a5-20261201/unified-managed-4e081494-source-delta.tar.gz \
  --overlay /Users/m1/builds/notebook-managed-native-6cf85a5-20261201/unified-managed-logical-8c5a9218-overlay.tar.gz \
  --destination /Users/m1/builds/notebook-managed-unified-d17898cb-20261201/source
```

4. Review `managed-materialization.json`: exact final manifest, 5,158 files, 5,146 intermediate bodies verified, both packet hashes, no links, unchanged retained base.
5. Only after fresh resource admission, build the simulator slice with the final published controller SHA:

```sh
python3 Tools/ManagedDocuments/ProductNative/build_apple.py \
  --root /Users/m1/builds/notebook-managed-unified-d17898cb-20261201 \
  --slice simulator \
  --native-dependencies /Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-simulator/native-dependencies.tar.gz \
  --controller-sha FINAL_PUBLISHED_CONTROLLER_SHA \
  --go-jobs 2
```

The device slice uses `--slice device` only after its separate budget is admitted. Each slice retains its commands, generated-module evidence and receipt. The retained toolchain is `/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go`. Compatible owned Go and module caches may be supplied through `--go-cache` and `--module-cache`.

**Admission requires the estimated additional 2.5 GiB plus the unchanged 2 GiB margin: 4.5 GiB of freshly observed free space.** The live 2 GiB floor stops only the owned build process group. The estimate is an admission rule, not a claim that current host capacity suffices. No competing native build may be launched.

## Build and source guards

The retained Tantivy controller SHA is `0c817669ad5c5868d3ad81ce9e8e19d5b308591a1763781b6ed3960cefb1811d`; the dependency archive SHA is `a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159`. Existing transformation receipts and actual symbol equality must verify before reuse. Go's LTO guard is retained.

Only gomobile's owned generated `gobind` module is derived. The original four native modules remain main modules. The launcher binds their exact source paths, exact MVS versions/replacements, go.mod bodies and original h1 authority. It verifies the whole source before and after derivation, including failure paths; it reports unchanged source only from a successful full comparison. Pinned 0664 source files are admitted only within the private 0700 owned tree, with exact modes still enforced.

Each slice must have correct arm64 platform metadata, minimum iOS 18.4 on every raw Go Mach-O member, both engines' required exports and exactly one Go runtime. The generated Swift probe typechecks the combined ABI, including `MobileStartBoundWithResult`. The source manifest determines complete Heart/Any linker identities; startup requires the exact corresponding runtime version.

Install only the verified slice into `Dependencies/ManagedMiddleware/Lib.xcframework` of the owned successor checkout. Use fresh DerivedData. Do not replace `Dependencies/Middleware/Lib.xcframework` or the standalone `Vendor/any.xcframework`. A later two-slice package combines only matching verified slices and preserves both receipts.

## Focused Apple acceptance

The following successor checks are authored and **pending** Apple execution:

| Check | Scope |
| --- | --- |
| `AnyManagedNativeCreationWorkflowTests` (9 on Darwin) | Swift/native fingerprint vectors, metadata-only lost-ACK recovery, read-only partial checks, explicit existing-intent resume, absent/terminal/legacy refusal, disappearance race, changed input, historical modified result, late revocation, actual protected-journal reopen. Controlled Swift responses are not a native-engine test. |
| `AnyManagedDocumentWorkflowTests` (7) | Preserved legacy-v1 child-creator recovery and protected journal behavior; verifies the additive metadata kind does not adopt old incomplete workflows. |
| `AnyManagedWorkspaceNativeTests/testRealManagedCreationDiscoveryOwnerCloseAndProtectedJournalReopen` | Actual existing application/Keychain/Space/session/journal and combined runtime. Includes v2 metadata-only recovery before and after native restart, historical completed resume, create/discovery, conflict and stale-owner close. |
| Actual Notebook/Pinkha product app build and navigation | Exact new facade/profile plus the independently pinned Notebook consumer; real owner lifecycle and user-visible routes. |

Existing transport/client-controller runtime checks may be reused only with their exact source/artifact boundary stated. Previously accepted standalone evidence does not establish the new combined runtime. Notebook's frozen workspace 13, durable unsent draft 6 and SwiftUI checks passed independently; no duplicate run is requested for byte-identical sources. An additive Notebook v2 recovery UI remains a separately owned source increment.

## Remaining product acceptance

The native v2 contract closes the local signed logical-identity and lost-ACK recovery gap for this account/Space in one retained SDK database. It does not create global cross-device uniqueness or turn an absent local receipt into permission to create again. Original input is required for explicit partial resume; metadata-only recovery cannot reconstruct a missing title/body. Legacy v1 missing IDs remain unresolved.

The facade is still paragraph-bounded and iOS/UIKit-mounted. It uses the existing device-only credential vault and mandatory recovery acknowledgement. No approved managed identity/recovery backend was found, so a no-phrase managed sign-in flow is not implemented. Full rich text/AsciiDoc/attachments and metadata parity, mounted macOS ownership, offline document edits/synchronization, migration/rollback, and actual two-app create/read/edit acceptance remain product work. Durable unsent local drafts are distinct from document synchronization and native recovery.
