# Existing OwnerRelease route: current Application 27.2 source follower

**Status: inactive, source-only. No archive, signing, export, validation, upload, simulator, physical-device, portal, cleanup or archive-transfer operation was performed.**

The existing route already implements local Archive/export, independent ASC validation, one authorized upload, and separate completion into an existing internal TestFlight group. A second controller is unnecessary. The concrete source gap was its legacy a3a9/Main56 product admission and Xcode 27.0 identity. This packet adds an explicit Application-only input path within that runner, plus the matching phase-binding extension in the existing ASC module.

The basis is `davidpovarsky/anytype-swift` commit `9b2d9f1e49812fb3cbdb64fac7dd2d7cfd7148bd`, tree `a5998e6b3f9e05973287788dec2b99ea27030361`. Root confirmed that the later Account4/T5 additions did not change the product, SDK, workflow or Fastlane roots. The Release beforeimages and current supporting inputs are authenticated whole sources. All six selected afterimages are unattached Git blobs with whole primary readback; this lane moved no ref.

## Existing route and original evidence

| Role | Existing path or retained locator | Exact original Git |
|---|---|---|
| Sole phase runner | `Tools/OwnerRelease/run_owner_release.py` | `7040a81769e34becf082b124d0eaf8364196fb01` |
| Profile, entitlement, source, Mach-O, archive and IPA checks | `Tools/OwnerRelease/release_contracts.py` | `f3e51b6567a5624deb026deb5505937c5b89bb2b` |
| Internal TestFlight completion | `Tools/OwnerRelease/asc_internal_delivery.py` | `82f31c092487271f5aeb34279f7b08f788ec14fc` |
| Original inactive archive request | `Tools/OwnerRelease/request.inactive.json` | `65b23db3f9919e38ba575bc2649456922d3fe981` |
| Original inactive internal-delivery request | `Tools/OwnerRelease/request.internal-delivery.inactive.json` | `9e41ac8a911af460ea59add9c7d5b877bd720a1e` |
| Complete combined original handoff | `docs/pinkha-wave3/20261130-owner-release-internal-delivery-and-minimum-os/` (retained handoff) | `364ca9cde0851c2a6b7aba3fb18812f89c652822` |
| Original source index / full inverse | Same normal evidence prefix | `9f9b0d2cacfef7aeb23051fc8ca0cfb3fc205b41` / `816bd00bdb2ee21f0c95b5956d90cf7935c55af9` |
| Original Root source/actual review | Same prefix | `054809dab182ea0a838af8c50535ee6dd8649c1c` |
| Actual original Release18 provider | Root-retained original execution | `823d0609c9bebe08874f223a992106dc389e2104` |

The actual Release18 run passed 18 source tests in 0.027 seconds plus six AST checks. Its provider duration was 1.36 seconds, original PGID 49112 was positively absent, and both original locks were released. The unchanged actual receipt is 15,354 bytes, SHA-256 `ec7033f5fa1c666bf97e54bbc8b431223d6a5859a1b8472340ff1e4d514c5701`. This remains historical source-check evidence. It was not an archive, signing, upload, current-product or physical-device acceptance run. It was not replayed, and it does not confer execution credit on this new Application branch.

## What the follower changes

There are six operational paths: two modifications and four additions, all under `Tools/OwnerRelease/`.

| Path | Operation | Selected Git |
|---|---|---|
| `run_owner_release.py` | Modify existing runner | `2a2a24d50c60eecbebdf8dc9a643b98c580d9696` |
| `asc_internal_delivery.py` | Matching Application-only binding extension | `d1a7a97ecea7f7095c8989182bbd7b5f6eee3132` |
| `release_application_inputs.py` | Add input/admission seam, no process owner | `c19c6a08bf63aa16cdcd48ce712c213710a81824` |
| `request.application.inactive.json` | Add inactive archive/validation/upload template | `ad121089ffe66c1fe4a261138f078788c950b44b` |
| `request.application.internal-delivery.inactive.json` | Add inactive completion template | `07ee675d31c2a99e130f5d12b615f1c66efe1956` |
| `application-product-input.inactive.json` | Add explicit product-only purpose | `5957c6a688ce0b939e56358c503dca529db30e3d` |

The source inverse contains 17 literal runner splices and one ASC splice. Both full forward and reverse joins close. Nineteen existing runner declarations and 37 existing ASC declarations remain byte-for-byte whole. `archive_command`, `verify_bundle`, `qualify_prior`, `asc_command`, `complete_internal_delivery`, the original `Budget`, closure and full-source snapshot remain whole. The entire `release_contracts.py` remains unchanged, as do both old request files.

The new helper reuses the whole current Common admission body and the original Application checkout method. It adds one private input-purpose entry, `release-archive-input`, with zero methods and zero cases; it does not modify the published Common manifest or invoke the component runtime. The sole import substitution binds the original Common body to its whole authenticated context. The added helper retains those exact input bodies and its own executed source in the Release evidence. Original App receipts and source snapshots are not translated into legacy Main56, build16 or 9b shapes.

The current input authority remains the actual 27.2 builder `6dfcc96f`, Application input helper `d82f2160`, generated-source reader `ff2a763c`, product admission `9612e807`, and six-stage custody `db690e00`. Original Common context/admission/manifest are `28e12f0e`, `64ab0406`, and `6c063e16`. Admission requires a genuine successful full Application receipt, both complete App/UI product families and descriptors, all 29 module trees, complete 64 native and 10 UI compiler membership, native49d, the original split generated-source provenance, and the actual 78-remote/one-Hanlin graph. A failed build or the successful resolver portion of a failed observation cannot satisfy it.

The source helper calls the unchanged `ApplicationInputs.checkouts` method at the actual Release resolver and post-archive stages. It supplies the method's exact source, specification, resolved-lock hash, physical-path/command functions and evidence retention fields. The original method verifies every remote checkout revision and clean state, exact local graph, and the whole lock/workspace state, retaining distinct originals for the two actual Release stages. The labels `after-resolve` and `after-app` remain that method's original stage API; the containing Release receipt identifies the real resolver/archive context and makes no full App/UI rebuild claim.

The selected SDK must already be physically installed. Its entire original inventory and the native XCFramework inventory are required. The original `prepare_sdk.py --mode application-v1 --check` is reused; the follower implements no installer or generator. Relocating the Application marker requires a separate Root-qualified proof for exactly four absolute path fields: the original installation receipt, original native-installation receipt, generated `Package.swift`, and generated unified metadata. Their referenced bytes must remain identical to the actual producer originals. Every other marker value must be equal. Both marker bodies are retained, and this runner writes neither marker nor SDK source.

The first unexecuted proposal had a genuine peer finding: its runner added four Application binding fields, while the old ASC module still hashed only the original fifteen. That would have refused internal delivery before an API operation. The selected ASC follower now adds the identical conditional fields—`sourceMode`, `toolchain`, `releaseApplication`, and `controls`. Both binding bodies are structurally equal, the old fifteen-field legacy branch remains intact, and both new inactive phase templates have the same complete controls. The first proposal and finding are retained separately.

## Toolchain and runtime distinction

The required current compiler is explicitly `/Applications/Xcode_27.2.app/Contents/Developer`, Xcode 27.2 / 27B52, Swift 6.4.2 with the original full version string. This is an admission requirement, not an observation that this named installation exists on the Scaleway Mac.

The original preflight's Xcode query remains. Nine additional bounded identity queries independently observe Swift and swiftc, installed SDKs, the three selected tool paths, and the device SDK path/version/build. The declared parent and child developer selection must match. Resolved tool and device-SDK paths must be physically inside the selected developer installation and remain stable across observation. No Xcode alias or global selection is created. The device SDK is observed separately from the admitted simulator product's SDK; neither the simulator SDK nor the original iOS 27.0 runtime is relabeled as a device build.

The existing exact Equatable and A2UI public approval records must already be present with the required bytes, owner and mode. They are rechecked against the actual remote revisions before and after archive. This seam reads and retains them; it creates no trust record and adds no validation-bypass flags.

The original Xcode 27.0 generation and typecheck remain source provenance. The current full App's 27.2 compilation and the eventual signed device archive are separate actual acceptance scopes. No generator replay is proposed.

## Concrete Release configuration and profile map

The scheme and configuration exist: `Anytype` / `Release-MiniAppsOwner`. The main target has the five shipping native compilation flags and the separate production-APS entitlement file `Config/Signing/AnytypeOwnerRelease.entitlements` (`f51b3739`). The main deployment target remains 27.0; share, notification and widget targets remain 17.0. The follower changes none of those settings or the original ABI/minimum-OS checks.

The current complete PBX source is `a680f42634ae298369a63733bccbba94b0a55292`, 164,434 UTF-8 bytes. All four owner Release target blocks still declare `CODE_SIGN_STYLE = Automatic`, empty `PROVISIONING_PROFILE_SPECIFIER`, marketing version `0.49.0`, and build `0`. These are current source declarations, not selected release values. The existing runner requires Manual signing, four explicit profile UUIDs, the existing owner certificate, and a separately selected nonzero build. Its original `-showBuildSettings` checks will refuse the unprepared source.

The historical four-target candidate mapping already exists as `42d3246ac9a386ab8f4f8dfd698ab00ae64aba2a`. It is explicitly inactive and does not choose the final Bundle identity.

| Target | Existing candidate Bundle | Retained profile ID / UUID | Remaining boundary |
|---|---|---|---|
| Anytype | `io.anytype.app.NA6HPWARQ2` | `9RF3H8H69R` / `0A466CDF-7A7E-4153-A179-F4EE2F61385D` | Retained profile lacked Multicast; no final owner choice or qualified installed main profile |
| Share | `io.anytype.app.NA6HPWARQ2.AnytypeShareExtension` | `229UX55GR2` / `87260B2C-E4A1-4282-B22F-05A21BED7B07` | Must match the final main Bundle and a fresh valid installed-profile qualification |
| Notification service | `io.anytype.app.NA6HPWARQ2.AnytypeNotificationExtension` | `38SUL7R597` / `E4EED30F-DD96-4CDD-BE87-C7A0F5444403` | Same final-identity/current-profile requirement |
| Widget | `io.anytype.app.NA6HPWARQ2.homewidget` | `NVG9HUHDN6` / `96311b3b-ceb3-461d-9f28-b343ca780c75` | Same final-identity/current-profile requirement |

The original verified map is `79d52696fa5de338b033db7011649c5bb0ec8cee`, SHA-256 `e3bb406527d152e18b5870fa7f412561eb0f5e716d537ed6af9cce4328a7e3f9`, from `/Users/m1/builds/_preflight/miniapps-owner-signing-20261125T222254Z/verified-release-signing-map.json`. This packet does not reread Apple state or promote those historical profile rows to new observations.

The existing distribution identity remains the required certificate SHA-1 `644940FCF25D1730DBD1BF7596AEBA7229E2B8FD` for team `NA6HPWARQ2`. The existing two-group design remains `group.io.anytype.app.NA6HPWARQ2` and `group.com.itorah.shared`. The live source declaration `Tools/MiniApps/owner-signing.json` is still `PENDING_APPLE_GRANT` with `profile_evidence_run_id: null`; the unchanged original verifier therefore refuses release admission until the genuine grants/evidence exist.

`Distribution/ExportOptions.plist` remains the upstream `MyTeam` / `app-store` template and cannot be used. The historical candidate export preview also used `app-store`; the existing final OwnerRelease validator requires `app-store-connect`, destination `export`, manual signing, the owner team/certificate, all four final Bundle-to-profile UUID mappings, and `manageAppVersionAndBuildNumber = false`. No ready export file or version/build number is fabricated in this packet.

## Four existing phases and their artifacts

| Phase | Original behavior preserved | Original retained output / acceptance boundary |
|---|---|---|
| Archive/export | Fixed genuine resolver, exact unchanged lock, device archive, complete signing/entitlement/architecture/minimum-OS checks, one IPA export and complete IPA revalidation | `Anytype.xcarchive`, `archive.xcresult`, all original command logs/results, source/input maps, archive/IPA inventories and signature/profile originals; `PASS_OWNER_RELEASE_LOCAL_ARCHIVE_AND_IPA` only after all checks |
| ASC validation | Original `altool --validate-app` on that exact IPA and source binding | Separate phase receipt/log; no upload credit |
| ASC upload | Fresh exact duplicate-absence qualification, one original upload and bounded processing-status command | Literal original upload/status logs and IPA; exit zero remains processing qualification pending |
| Internal delivery | Exact original upload/source/IPA, existing group, existing owner-approved legal classification, bounded Apple observations and at most the original two allowed writes | Requires actual processing `VALID`, existing group association and `IN_BETA_TESTING`; `READY` alone is insufficient |

The runner remains in the existing pinned-SSH, normal `m1` signing context. It uses the original signing helpers and never records credential values. Original source, native environment, profile, ABI, ZIP/path/link/mode and signed-code checks remain strict. There is no automatic profile/identifier creation, provisioning update, version increment, external group, public link or App Store release action.

## Remaining concrete gates

1. **Actual current products and acceptance.** No successful current 27.2 full App/UI product tuple is selected by these inactive templates. The last App3 attempts were cancelled before a runner/steps/artifacts; that is not a compiler or acceptance result. Root must bind a genuine successful product plus independently completed source/runtime acceptance.
2. **Final Bundle and Multicast decision.** The bounded Asana scan at 18:22:52–18:24:07 UTC found no newer final choice or exact capacity handback. Its whole record is `1c5f288b6f2573dea80faed0475d8b7a0f214f9d`. F story `1221029933373597` at 17:49:50.959 retained Bundle/Multicast blockers; HQ `1221030637718555` at 18:08:34.210 retained the same. Apple task `1220828323139535` still had its latest relevant comment `1220972106233858` dated November 29 at 06:06:43.983. Request `XQ2TUWC284` remains unknown; missing entitlement is not proof of request denial. No new portal observation occurred here.
3. **Installed profiles and source signing declaration.** The main profile must actually grant Multicast and production capabilities. All four existing installed profiles and the certificate must qualify under the final Bundle map. Exact per-target Manual settings, the verified owner declaration and final export options are still required.
4. **Explicit release version/build.** Both new requests retain `version: null` and `build: null`; `0.49.0` / `0` in the current PBX is not an authorized release selection. A fresh no-duplicate ASC proof remains required immediately before any upload.
5. **Actual Mac toolchain and capacity.** The selected named 27.2 installation, Swift, tools and device SDK must be observed on Scaleway through the original preflight. The unchanged default fresh admission is 53,821,308,928 bytes: 2 GiB live floor + 128 MiB concurrent reserve + 48 GiB owned cap. The 48 GiB allocation is a retained source estimate, not a measured release archive allocation. The last App15 resource observation was only 3,164,971,008 free bytes and a busy maintenance lock before traversal. This is a dated observation, not current admission; no capacity handback or cleanup authority was inferred. Root separately reported an 18:52 archive-helper READY observation and `df` free value 4,726,348 KiB (4,839,780,352 bytes); that message is not a Release build-admission receipt, and no new Mac probe was made here.
6. **Exact materialization and source custody.** Root must retain the genuine complete source, commit the actual resolved lock, approve only the existing narrowly allowed signing/evidence/control followers, provide whole physical input inventories, and explicitly qualify the four marker path relocations. Original source mutation and arbitrary dependency replacement stay forbidden.

All request authorization flags, final Bundle IDs, version/build, profile qualifications, actual product references, marker relocation proof, legal/group identifiers and upload bindings remain unbound or false. No blocker is waived by the source follower.

## Evidence retention and archive policy

This source packet is repository-backed. It does not copy the repository to a second storage system. The newly required encrypted Development Archive is the future cold-artifact route: the existing `dev_archive_crypt:` and immutable `archive-object.py`, one owner per object, explicit project/run paths, exact size/hash and verified readback/restore.

For a future closed IPA, xcarchive, xcresult, signed app or evidence tree, Root must select an appropriate metadata-preserving container and restore recipe, then admit any needed staging space or separately reviewed streaming transfer. An ordinary object copy does not preserve filesystem metadata. No active workspace, source, product or evidence copy may be retired without unchanged hashes, owner/lease/open-file checks, restore proof, retention/acceptance gates and authorized exact deletion. Root is the sole prospective owner of the separately discussed closed Host441 archive. **Actual transfers and local retirements in this lane: zero.**

## Validation scope

The six selected sources were whole-primary-read back. The 18 literal code operations reverse exactly; the three inactive data derivations reverse through 39 typed operations. All changed Python parses as source. The runner and ASC Application binding bodies have identical ASTs, and both inactive requests retain the same complete controls. The independent Mini peer found and closed the binding defect described above and did not invoke candidate code. Its whole-primary-read-back handoff is `30725cecd8d235c882750428a3fd6a96ecf256f4`, review `36cd2862a85369b29c63eab8bd2271877a47a946`, declaration proof `042755a0a2383e1d9bb48663a2e794c9b6193e02`, and template/source join `28304f6ca2d1a4313a0f179d22042f91a203fd81`.

No candidate imports, tests, host/API observations, artifact intake, compiler, signing, upload, archive transfer, dispatch or ref change occurred. The new admission/resolver/toolchain branch remains **NOT_RUN**. Root owns independent whole-inverse review, normal source publication and any later activation.
