# Exact Release framework signing repair

## Observed failure and scope

The authoritative SDK run [46373874480](https://github.com/davidpovarsky/anytype-swift/actions/runs/46373874480), source f2e76fd5116c46ece7a78f7b7dfd1a8e00918977, passed the original complete Debug prerequisite. Both Release framework compilations and their last Apple ad-hoc signing commands succeeded. Both Release jobs then failed in the downstream export-preservation parser, before external consumer acceptance:

- Simulator job 141724151807: the real 163,955,024-byte original editor has 141 load commands / 14,936 command bytes, while the parser imposed an arbitrary 128-command maximum. Its arm64 MH_DYLIB / platform 7 identity and exact command extent were retained.
- Device job 141724151803: original AmplitudeCore 1.1.0 uses the valid legacy LC_VERSION_MIN_IPHONEOS command [37,16,720896,1179904], while the generated-framework parser admitted only LC_BUILD_VERSION.

Neither failed Release job is admitted. These controls grant no full SDK, app UI, device runtime or TestFlight acceptance.

## Narrow implementation

Both existing Release parser copies remain identical. The command-count bound now follows the minimum eight-byte load-command size: count is positive and no greater than sizeofcmds divided by eight. The exact command walk, per-command bounds, arm64/MH_DYLIB identity, platform, install name, file-backed sections, LINKEDIT, signature allocation and all non-signature bytes remain verified.

The generic parser still rejects legacy platform commands. A separate AmplitudeCore-device path first admits the exact eight original archive members, every byte/size/mode and original iPhoneOS Info.plist identity. Only then can Apple add the ad-hoc signature to an owned export. That path accepts exactly the original legacy command and still applies the same signature-only preservation checks. The original Simulator AmplitudeCore helper is unchanged.

The profile comes from the existing package revision 13fd0eb0aa080816ffa409669758b2e8787322b2, version 1.1.0. The [original package manifest](https://github.com/amplitude/AmplitudeCore-Swift/blob/13fd0eb0aa080816ffa409669758b2e8787322b2/Package.swift) pins AmplitudeCore.zip SHA256 2c0fbe60170efdf0b634ae73298803880098e1d352c9afef2baface15b45070c. The independently retrieved archive matches that checksum. Its unsigned device executable is 312,544 bytes / SHA256 e9f364292f48570d7ceda63ab3ec553631e1c775cd48f8a431887492b13f5fb1.

The retained actual device export independently matches all seven original nonexecutables and all eight modes. Its complete unsigned executable preimage matches the original after masking only the existing documented signature-allocation fields and added command. This is a post-seal comparison, not a fabricated pre-seal execution receipt. The exact receipt is actual-export-upstream-closure.json in windows-origin-evidence.tar.gz; the manifest binds its original raw bytes.

The source change is confined to downstream-owned verification and a focused regression step. Original Anytype/UI/Heart/protobuf/engine code, package pins, compiler flags, existing workflow steps, original source/owner/SDK/native gates, deadlines and original native test selectors are unchanged.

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
