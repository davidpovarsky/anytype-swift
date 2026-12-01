# Explicit combined managed-document build packet

## Frozen source and scope

This isolated product experiment uses `PINKHA_ANY_NATIVE_ARTIFACT=verified-unified-managed-v1` and `Dependencies/ManagedMiddleware/Lib.xcframework`. The original `verified-unified-v1` profile, original middleware artifact, and the separately frozen standalone `verified-managed-v1` candidate remain separate.

| Input | Exact authority |
| --- | --- |
| Combined native snapshot | `4e0814942a5cf3086b1a0a3338f7f967668d7358` |
| Combined native tree | `00634a2459158c660f38725e6beb7a98a89c877e` |
| Complete source manifest | `ece2c7c6ceb309733d8338133b45fec50ea2871bfaea7adcb18e80315e5e6cf1` |
| Source closure | 5,146 regular files; 92,918,139 bytes; exact per-file mode/size/SHA-256 |
| Restored predecessor | 5,133 files, full manifest `49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35` |
| Managed native overlay predecessor | `3a4260db3df653bfc29689ce3ae50d6e1d2abdf9` |
| Retained Mac base | 4,930 files, full manifest `e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07` |
| Exact compressed delta | 2,589,436 bytes; `97a7daaf4a4943106dcf0c293769c1391e25c7bdc559a5cc41b398b241f26836` |
| Delta composition | 481 new/changed bodies; 4,665 copied unchanged; no removed source |
| Qualified MVS | 764 modules including the four original main modules; `qualified-mvs.json` SHA `a2535045da8b67311c864826490422351731fc65de89515adfef74723fdb425d` |
| Qualified workspace checksums | `161b3540da802c569e9a71805c179abebe2e258c9e93f5ba46dadd643c666023` |
| Notebook product consumer | Published `2e518b92663379d654b4ff7e0511dfa6d99fddb2`, tree `cc6f2eaddf0f2eb369ce2443b4ddd976d0ddf54b` |

The four `sourcePins` in the new manifest identify the owned aggregate Git snapshot and its explicitly mapped subdirectories. Historical upstream pins are retained only as provenance; they are not substituted for the complete file inventory.

Source reconstruction, the authenticated native HTTP test and the full Google materialization rehearsal passed. The new combined Apple artifact, Swift compilation, mounted app workflow and two-app acceptance are **not yet passed**. A build receipt is compiler/provenance evidence only.

## Source verification already performed on Google

The full current predecessor was recovered without regenerating or guessing any source body. The reviewed managed overlay was applied to that exact closure; Heart and Sync source bodies remain unchanged. The discovery addition was then tested under the original four-module workspace with Go 1.27.4.

The actual authenticated HTTP job `job_dc739df95802` passed on final native `4e081494`. It includes managed creation/read/edit, conditional-write refusal and reopening, bound discovery, ordinary-root exclusion, keyset advancement and the exact 16,384/16,385-byte title boundary. Its original JSON event log SHA is `d133abc597a5cc2ab2d856557acf47dd9d573cca668a82cbe6a1c2e932518e5d`; the actual module graph SHA is `7d874b1cc9bf47ae9c9f6ea9a41d93185750beae8e055f458d6a70154f37b394`.

The materializer was exercised against the complete reconstructed retained base on Google, then checked every final body, size and mode and the absence of links. Rehearsal log SHA: `03890088a00a656dcd2a3aeaa6f8b8c9a1c4a81c4fe2beb6decccbd133f3553c`. An initial mode-enumeration refusal was preserved separately: 24 reviewed overlay files have the pinned mode 0664 inside private 0700 directories. The corrected materializer still enforces every exact manifest mode.

## Authorized native owner sequence

The sole Apple owner must use a fresh isolated build root and the final reviewed product controller commit. No command below authorizes use of an existing personal runtime or replacement of a production framework.

1. Verify the published product checkout/tree and packet hashes. The source delta is already privately staged at:
   `/Users/m1/builds/notebook-managed-native-6cf85a5-20261201/unified-managed-4e081494-source-delta.tar.gz`.
2. Create a new private build root such as:
   `/Users/m1/builds/notebook-managed-unified-ece2c7c6-20261201`.
3. Materialize from the read-only retained source using the final controller:

```sh
python3 Tools/ManagedDocuments/ProductNative/materialize_source.py \
  --base /Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-simulator/source \
  --delta /Users/m1/builds/notebook-managed-native-6cf85a5-20261201/unified-managed-4e081494-source-delta.tar.gz \
  --destination /Users/m1/builds/notebook-managed-unified-ece2c7c6-20261201/source
```

4. Review `managed-materialization.json`. It must report the exact 5,146-file manifest, no links and no retained-base mutation.
5. Build the simulator slice first, supplying the exact final published controller commit in place of `FINAL_CONTROLLER_SHA`:

```sh
python3 Tools/ManagedDocuments/ProductNative/build_apple.py \
  --root /Users/m1/builds/notebook-managed-unified-ece2c7c6-20261201 \
  --slice simulator \
  --native-dependencies /Users/m1/development/anytype-d-active-20261125/native64-apple-20261128/pinkha-dual-native-v1-e30582913f15-simulator/native-dependencies.tar.gz \
  --controller-sha FINAL_CONTROLLER_SHA \
  --go-jobs 2
```

The device slice uses the same command with `--slice device` only after the owner admits its disk/resource budget. Each slice has separate output, commands, generated-module evidence and receipts. Existing successful native dependencies and exact binding tools are verified before reuse.

The retained toolchain is `/Users/m1/toolchains/anytapy-go1.27.4/go/bin/go`. The default cache locations are the established Go 1.27.4 and module caches; the owner may pass actual compatible owned paths through `--go-cache` and `--module-cache`. No toolchain or credential change is required. Admission requires the estimated additional 2.5 GiB **plus the unchanged 2 GiB margin**; a separate live 2 GiB free-space floor stops only the owned build process group. A failed attempt is retained, not silently overwritten or declared unchanged.

## What the build verifies

The builder retains the original Tantivy dependency verifier (SHA `0c817669ad5c5868d3ad81ce9e8e19d5b308591a1763781b6ed3960cefb1811d`) and archive (SHA `a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159`). It verifies the preserved transformation receipts and actual native symbol equality; it does not disable Go's LTO guard.

Only gomobile's owned generated `gobind` module is derived. The four original native modules stay main modules. The generated launcher checks their exact source directories, every MVS module/version/replacement, exact go.mod bodies and original h1 checksum authority. Lazy omitted JSON checksum metadata must still be backed by the original exact checksums; no historical exception list or disabled checksum verification is used. Full source verification runs before and after derivation, including failure paths.

The final slice must have the correct arm64 platform metadata, minimum iOS 18.4 on every raw Go Mach-O member, both engines' required native exports and exactly one set of Go runtime initialization symbols. A generated Swift entry probe typechecks the actual combined ABI, including `MobileStartBoundWithResult`. The source manifest determines the complete Heart/Any linker identities, and `AnyEmbeddedRuntime` requires the exact matching full Any runtime version before starting.

## Consumer artifact and acceptance

Install only the verified new slice into `Dependencies/ManagedMiddleware/Lib.xcframework` of the owned product checkout. Use fresh DerivedData for this exact profile. Never replace `Dependencies/Middleware/Lib.xcframework` or the standalone `Vendor/any.xcframework`. For a later two-slice package, combine only the matching verified device/simulator frameworks and retain both original receipts.

The following focused tests are authored, pending Apple execution:

| Check | Scope |
| --- | --- |
| `AnyManagedDocumentWorkflowTests` (7) | Real creator state machines with controlled native replies; lost object/paragraph ACK refusal, same-ID conflict, late revocation, stable child identity and actual protected-journal reopen. |
| Existing `AnyManagedDocumentTransportTests` (4) | Bound authenticated transport, opaque ID and paragraph-CAS rejection, original owner lifetime. |
| `AnyManagedNotebookRuntimeTests/testExactNotebookClientControllerAndNativeReopen` | Actual native runtime, authenticated HTTP and exact Notebook client/controller; the new profile is an additional explicit selection. |
| `AnyManagedWorkspaceNativeTests/testRealManagedCreationDiscoveryOwnerCloseAndProtectedJournalReopen` | Actual existing application, synthetic Keychain account, Space/session/journal owners and combined native runtime; create/discover/reconcile/reopen and stale-close boundaries. |
| Notebook's published workspace probe (13) | Runtime-independent product controller/adapter state; distinct from actual mounted app acceptance. |
| Actual product app build and navigation | Must use the published Notebook consumer and this exact facade/profile, with its existing account/backup/Space owner. |

A successful native test does not finish real two-app UI acceptance. The latter still needs each actual product route, user-visible editing behavior, lifecycle and recovery checks. See the facade contract and P1 task for the complete requirement scope.

## Explicit remaining product requirements

The current facade is paragraph-bounded and iOS/UIKit-mounted. It has no managed identity/recovery backend and does not remove the existing recovery acknowledgement. The current protected vault is device-only. No approved managed-auth/recovery service contract was found in the reviewed owner source.

The caller creation UUID is currently journal identity, not immutable native logical-document identity. Wholly lost object or first-paragraph acknowledgements remain unresolved; no title matching, inferred identity or automatic redispatch is permitted. Native signed-root logical UUID and exact idempotent outcome recovery are the next source increment, using a new checkpoint after this frozen candidate.

Full rich text/AsciiDoc/attachments and metadata parity, mounted macOS ownership, durable offline edits and restart behavior, migration/rollback and actual two-app create/read/edit acceptance remain open. These are product work; a component test or environment limitation must not be substituted for them.
