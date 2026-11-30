# Exact Release framework signing repair

## Observed failure and scope

The authoritative SDK run [46373874480](https://github.com/davidpovarsky/anytype-swift/actions/runs/46373874480), source f2e76fd5116c46ece7a78f7b7dfd1a8e00918977, passed the original complete Debug prerequisite. Both Release framework compilations and their last Apple ad-hoc signing commands succeeded. Both Release jobs then failed in the downstream export-preservation parser, before external consumer acceptance:

- Simulator job 141724151807: the real 163,955,024-byte original editor has 141 load commands / 14,936 command bytes, while the parser imposed an arbitrary 128-command maximum. Its arm64 MH_DYLIB / platform 7 identity and exact command extent were retained.
- Device job 141724151803: original AmplitudeCore 1.1.0 uses the valid legacy LC_VERSION_MIN_IPHONEOS command [37,16,720896,1179904], while the generated-framework parser admitted only LC_BUILD_VERSION.

Neither failed Release job is admitted. These controls grant no full SDK, app UI, device runtime or TestFlight acceptance.

## Narrow implementation

The immutable DeviceRelease parser remains byte-for-byte equal to the original BASE c8ebfb37bf153e15f02d1d8f6e399e2cb5d8496a (SHA256 8225c25377750d9b8f369fe005efb2c4da94323e0378d4c911cf194ecfe59cd1). Only the explicit HostedRelease adapter carries the repair (SHA256 da2933575783c6e5c620b24aaf0629be5e03e96a9235d77fdc69f559109f55ec). The existing CONTROL_ADAPTATION manifest records five unique reversible edit blocks; the unchanged full inverse guard must reconstruct every original validation file exactly. The command-count bound now follows the minimum eight-byte load-command size: count is positive and no greater than sizeofcmds divided by eight. The exact command walk, per-command bounds, arm64/MH_DYLIB identity, platform, install name, file-backed sections, LINKEDIT, signature allocation and all non-signature bytes remain verified.

The generic parser still rejects legacy platform commands. A separate AmplitudeCore-device path first admits the exact eight original archive members, every byte/size/mode and original iPhoneOS Info.plist identity. Only then can Apple add the ad-hoc signature to an owned export. That path accepts exactly the original legacy command and still applies the same signature-only preservation checks. The original Simulator AmplitudeCore helper is unchanged.

The profile comes from the existing package revision 13fd0eb0aa080816ffa409669758b2e8787322b2, version 1.1.0. The [original package manifest](https://github.com/amplitude/AmplitudeCore-Swift/blob/13fd0eb0aa080816ffa409669758b2e8787322b2/Package.swift) pins AmplitudeCore.zip SHA256 2c0fbe60170efdf0b634ae73298803880098e1d352c9afef2baface15b45070c. The independently retrieved archive matches that checksum. Its unsigned device executable is 312,544 bytes / SHA256 e9f364292f48570d7ceda63ab3ec553631e1c775cd48f8a431887492b13f5fb1.

The retained actual device export independently matches all seven original nonexecutables and all eight modes. Its complete unsigned executable preimage matches the original after masking only the existing documented signature-allocation fields and added command. This is a post-seal comparison, not a fabricated pre-seal execution receipt. The exact receipt is actual-export-upstream-closure.json in windows-origin-evidence.tar.gz; the manifest binds its original raw bytes.

The source change is confined to downstream-owned verification and a focused regression step. Original Anytype/UI/Heart/protobuf/engine code, package pins, compiler flags, existing workflow steps, original source/owner/SDK/native gates, deadlines and original native test selectors are unchanged.

## Original adapter admission correction

Run [46398918526](https://github.com/davidpovarsky/anytype-swift/actions/runs/46398918526), source 63ae984817c183f74d6ea550930d0b9d22f09a63, passed the original ownership controls and all nine new signing regressions. It failed closed during ADMISSION in 1.35 seconds, before native restoration or compilation: the preceding repair had also changed the immutable DeviceRelease original and omitted the explicit HostedRelease inverse declaration. The error was "An original framework validation changed outside the explicit new adapter".

This correction restores the original DeviceRelease bytes and adds only the exact five reviewed HostedRelease edit blocks to the existing adaptation manifest. The original verify_adapters implementation, its schema, original BASE/hash/byte checks, unique inverse checks, all other 18 adapter records and all runtime/source predicates are unchanged. The repaired HostedRelease parser and its pinned Amplitude helper/profile retain their already tested bytes; the earlier actual Apple controls are reused only for those exact bytes. Historical evidence still records the scope actually tested at 63ae; it is not rewritten as if the corrected admission had already run.

The corrected frozen source 9f26bc8bc73a2fbfbe1a4059fc3fc2e22a54a75b passed the actual unchanged verify_adapters function for all 19 adapters against real BASE Git blobs. Changed original bytes, changed adapted bytes, a missing inverse edit and undeclared inverse content were each refused. The existing six consumer/inverse tests and nine Hosted signing tests also passed. The small hosted-adapter-admission-controls archive retains exact commands, raw results and failure receipts. Its first Windows archive attempt was refused for automatic CRLF conversion; the passing run used command-local core.autocrlf=false/core.eol=lf and independently compared every physical control input to its exact committed blob, with no validator normalization or global configuration change. Hosted job/environment admission was not simulated.

The authentic failed FINAL asset 812182523 is 1,733 bytes / SHA256 33c21a12a3c136e86bb3d8aa4b75bbac61d215bd2b1fac1c97daa86d1b7032d1. Its raw four-file packet asset 812182125 is 4,121 bytes / SHA256 48a90daa3647357b030ee2e187f2540405e1c942d8e3c9d73dcecb45e7034c9b. No SDK qualification is granted by this admission-only attempt.

## Evidence location under the original producer contract

Run 46402867277 at a613f3494a41fd4247e911209327686360385be6 passed the actual hosted inverse guard, then failed the unchanged original source-only admission because this evidence had been added outside the explicitly permitted producer area. Its source-admission receipt names the former top-level README path. No framework or native ABI build ran.

The evidence now lives under the already permitted Tools/OriginalEditor/HostedSDK area, beside the producer's existing source-review evidence. All original source-admission predicates and permitted-path rules remain unchanged; the former paths remain in the failed commit history. The actual failed FINAL asset 812267394 has SHA256 6e5cfe1531e4522b792fee186efcb777f28a23693a8430dcf6e14daf2ab63148; the raw 125-member packet asset 812267012 is 42,591,249 bytes / SHA256 7f1868c589a8b63fea2fcac848ec9b860589c30dbb5b063e3c150f353640cdb6. The source-only error is not native build evidence.

The complete unchanged original source observation passed locally on frozen source 4916344a260fb5cc69853dbed9670150b1bf4515 against a real clean c8 BASE checkout. This invoked hosted_shared_torah_source.observe, including the original generated-source and assistant dependency lineage, plus all 19 exact inverse adapters. All 66 unrelated package pins remain unchanged, with zero generated-source or native-ABI changes. The first local observation stopped on a missing historical Git object; the exact original 4b06226c owner commit was authenticated and fetched, without a predicate/source change. Both attempts and the real hosted failure are retained in full-original-source-admission-controls.tar.gz. No GitHub execution identity, full SDK, native app or OS acceptance was simulated.

## Actual verification

- **24 actual-binary controls PASS** on Xcode 27.0 / build 27A266a. Both prior parser failures were reproduced from authentic input. Eight real setup/signing/strict-verification/identity commands ran. The real original editor reseal and original AmplitudeCore first seal preserved every non-signature byte. Changed machine code, UUID, platform, SDK, command counts/bounds, missing members and changed resources were refused. Original inputs were unchanged.
- **9 focused signing regressions PASS** against the exact final HostedRelease parser: the five original signing controls are inherited unchanged, plus four command-count/legacy-scope regressions. The canonical workflow now runs them in a separate early step without removing or narrowing an existing test.
- **4 original graph controls PASS** on macOS with genuine POSIX file semantics.
- **5 current authoritative Release surface controls PASS**, retaining all 276 required current public declarations and 22 Debug declaration absences.
- The original fixed top-level discovery contract is unchanged. HostedRelease/DeviceRelease have no package initializer and the new nested test does not enter that original discovery set.

The whole historical DeviceRelease/test_release_controls.py is **not reported PASS**. Its optional old positive surface fixture expects 89 declarations/seven facades and refuses the current 276/ten-facade contract. A preliminary Windows execution also encountered unavailable os.O_NOFOLLOW; actual macOS results and the preliminary staging failure are retained. That historical file and its predicates were restored byte-for-byte. The canonical producer instead calls HostedSDK/test_current_release_surface.py from hosted_sdk_job.py, then evaluates real compiler graphs through the current HostedRelease/release_surface.py. No required gate was skipped; authoritative-call-trace.json records the exact references.

Actual full SDK qualification still requires a fresh successful original three-job producer run. Physical-device and editable-editor acceptance are separate requirements.

## Evidence custody

The compact sdk-release-seal-controls.tar.gz contains 52 real source/input/signing/test records, including failures, commands, outputs and exact source hashes. Its digest is in sdk-release-seal-controls.manifest.json.

Original private raw packets remain preserved:

| Platform | GitHub release asset | Bytes | SHA256 |
| --- | --- | ---: | --- |
| Device | 812013288 | 442241235 | 6ceb1a675fa9bb80ded4c75fafea52191a8346977751a19e0d2654b21fad0391 |
| Simulator | 812000386 | 479041294 | 6a90793cd546c7844037fd1c7f27441b161d9909455eb88f82c703b6dd431550 |

The actual Simulator main executable SHA256 is 4c989d9f1084463362f6fe264c8db4bbd79fe5f01dfb15738a5e62bb48f7f4e9. The actual sealed device AmplitudeCore SHA256 is 540c54683090ed0e0287475c0c8a571aeb317ba1a007249832e9c2d7386a136b. Full inputs are referenced by the exact original private custody packets and pinned upstream archive; they are not duplicated into source.

The normalized actual main payload is 91f94bcd220f19ef5311ba408f9ac6abd74724d06dee402e0915282093ff44bc; the normalized original AmplitudeCore payload is 47685f37de8f40baacde199567ea0cd6faa26f918a040e639c5280f70e2c54bb.

Apple's Mach-O definitions describe ncmds, sizeofcmds, the eight-byte load-command header and the legacy iPhoneOS version command: https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h .

Rollback is a revert of this isolated verification commit. It does not modify or invalidate the preserved original source, raw failures or dependency input artifacts.

## Explicit Hosted prerequisite source-pin refresh

Run 46407054117 at b8841fcaf40de3ecc8d0890482ea8b94d319d4dd passed the
complete original source admission and all 19 inverse declarations, then stopped
at ACTUAL_PINNED_DEVICE_EXPORT_PREFLIGHT with the authentic error
“An original device export prerequisite helper differs”. Its FINAL, PACKET,
raw-retention identity, source observation and selected original command receipts
are retained in hosted-prerequisite-source-controls.tar.gz. The original private
raw part is asset 812357757, 42,674,799 bytes, SHA256
0ad83209ea1a041eac24f2be3ee77aab6dd7cf83c9fcb28a23286e754c46f75a.

The two explicit device export profiles still pinned the Hosted signing adapter
to its old 8225c253 identity. Commit 045c2deb4d1f170d5efd9e03366f540c366ba5b6
updates exactly 21 SHA256 literals across the nine files enumerated in
hosted-prerequisite-pin-graph.json. Every other byte and every file length is
unchanged. The actual Hosted parser remains da293357, and immutable
DeviceRelease/release_signing.py remains 8225c253. No assertion body, path policy,
inverse predicate, framework input, workload, deadline or acceptance requirement
changes.

The exact original Apple fixture CLIs executed against that frozen source and
the genuinely prepared Hanlin 9bcdecfc input: two actual libssh2/OpenSSL device
exports, all fifteen original expected refusals, and one actual prepared Python
device export passed. The combined owned fixture closure remained 116,489,064
bytes under the original 128 MiB bound, with the original OS reserve intact.
The original commands, full results, source bindings, preparation receipt,
earlier local wrapper/path setup failures and an inventory of all 1,713 retained
raw evidence files are in actual-hosted-prerequisite-fixtures.tar.gz (76 text
members, SHA256 b15eae19275839676c16820d7f52e65afc06b274a7187d0cb6207c28745822c2).
Actual raw preimages, signed outputs and the two deliberate dangling-link
refusal fixtures remain in the owned Mac stage; those links are recorded as
metadata and are not followed or put into the evidence archive.

The complete original inverse/source observation also passed at 045c2deb:
19 adapters, 66 unchanged unrelated package pins, zero generated-source or
native-ABI changes. The verify_adapters function body is unchanged. These are
component and source-control results only. No SDK, app/native UI, archive,
App Store or TestFlight acceptance is granted; the full original producer must
still succeed.
