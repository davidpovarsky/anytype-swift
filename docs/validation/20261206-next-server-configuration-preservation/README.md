# Original server-configuration preservation — qualified component14

Conversation conv-255b921ab603498188a57fe1ea49dfdb; worker agent-3f0aa566e5f5467cb3a39b8f30884658 / chat-f5a7a372d31b4181a25a185af4a8ccc8.
Asana: https://app.asana.com/0/1219604672449660/1221197850964067

Base: b38831d633be8c37fd8a3b8dc2a426bf1f58c0eb, verified qualified branch.
Fresh upstream develop: 7f4faf14b1d14274564a182c223d408527ce028f.
Original upstream storage blob: 992f9bdfa89de65dbca875bdcd277c0ec79e7ee1.
Current private-storage integration blob: 7f5fa2d31805f36a03677df7bd37ebf745e5f2d3.
Both original install paths delete the destination before their fallible operation.
The original private migration and fail-closed migration error are preserved.

## Ownership and provenance

Fresh audit at 2026-12-06 04:36–04:37 UTC: exact proposed paths clean in 50 Mac1, 48 Mac2 and 30 GCP working trees. The GCP bare mirror is not a worktree; missing registrations remain untouched. Asana project, engine C/E/master, Development Heartbeat and GitHub storage/config branches were read. Original producer, SDK, Go, Journal, Heart, middleware, migration, connection and analytics scopes remain held by their owners.

The user explicitly requests original-engine/storage preservation. AGENTS.md standing authorization and root's exact scope approval cover this narrow upstream-owned correction. A downstream wrapper cannot make the private original delete/copy operation atomic or distinguish a swallowed startup directory error. Only the existing original implementation is changed; no parallel persistence layer is introduced.

## Baseline admission changes, without the fix

- The sole Codable NetworkServerConfig enum and isLocalOnly body move byte-for-byte to NetworkServerConfigValue.swift. Its two original protobuf/analytics extensions remain byte-identical. App Sources is an included PBXFileSystemSynchronizedRootGroup, so the real App owns the new source without project or SDK changes.
- The no-argument initializer keeps its original preference key/default and Documents/ApplicationSupport paths, delegating to exact input injection for isolated tests.
- The original copy/install block is extracted after the unchanged public security-scoped access guard. It still deletes then copies. Tests of this phase do not qualify document-picker authorization.
- The original startup selection validation is exposed as a throwing static phase, but this baseline still swallows the directory listing error and substitutes an empty list. Its anytype/localOnly/file membership policy is unchanged.
- Base64 delete/plain-write behavior is unchanged.
- Thirteen new XCTest methods use the original type/storage/real UserDefaultStorage and actual filesystem operations. Every directory and preference key is unique to the fixture. The unchanged normal missing-YAML→anytype policy is tested explicitly.
- No tests use real user settings, actual production serverConfig keys, production Servers folders or fake SDK/model types.

## Native boundary

The named OriginalServerConfigurationValidation package consumes the real App sources by symlink and depends on full unchanged original AnytypeCore and PinkhaKit packages. PinkhaKit retains TorahInspectorKit fc4b0aca347e6ad9f9172231b3f06d0fba184fea. Original Core consumed pins are retained; generated lock/source inputs must be measured before native compilation.

At the first baseline publication, baseline native was NOT_RUN. The actual later results follow below. App/connection/security-scoped document-picker/iPhone/iPad: NOT_RUN. No migration suite or producer suite is rerun, and no power-loss/crash-durability or cross-process selection atomicity is claimed.

## Actual native acceptance and retained failures

The corrected component passed all **14 XCTest methods** on 2026-12-06 at **05:21:04 UTC**, native PID 70771, exit 0, with no skipped or expected-failure cases. The observed destination was real arm64 Mac Catalyst on Mac1, Xcode 27.0 / 27A266a. It did not boot a simulator. Product and fixture source was frozen at **6c57c0cc82c9e70cf819b2f273be680378c74a05**.

| Phase | Actual source | Result | What it establishes |
| --- | --- | --- | --- |
| R3 original baseline13 | 4fb105cae7953586083bacf1e6d99d5ac8c43e35 | 5 PASS / 8 FAIL | Five genuine storage defects plus three Darwin URL-alias fixture failures |
| R4 unchanged baseline13, filesystem assertions corrected | 1916b87ca7cc560ccfe23203e49bb32ddc172ff4 | 8 PASS / 5 FAIL | All five genuine failures remain with correct filesystem-identity assertions |
| R5 first candidate13 | d0657dd05c34a48c83b8a3f368f9ccb00f0024a7 | 9 PASS / 4 FAIL | Propagating Cocoa516 for an existing directory blocked four valid success paths |
| R6 corrected candidate14 | 6c57c0cc82c9e70cf819b2f273be680378c74a05 | 14 PASS / 0 FAIL | Corrected13 are unchanged; one additive actual-file guard verifies both import routes |

R4 changes only four URL assertions to compare actual realpath and inode. Inverting those four changes and removing the helper restores the whole original R3 fixture exactly. No native ID, network selection, byte, content, publication, or failure assertion was canonicalized or weakened. R6 adds one method; removing only that method restores the entire R4/R5 fixture (SHA256 b32befbc2c1a340c6e7c5ea06e12262f5f0844cda5d6e0e830a9dcb996c136f7).

The accepted original implementation reads the authorized source before destination mutation and writes with Foundation's atomic replacement. It propagates genuine directory-enumeration failures so initialization retains the selected network. Directory preparation accepts only Cocoa file-exists after actual FileManager attributes prove the existing item is a directory. Regular files, symbolic links and every other error remain rejected. The original normal confirmed-missing-YAML fallback, schema, keys, factory, migration and security-scoped entry point remain unchanged.

The complete native source closure comprises **292 measured Git source inputs**, **3 actual-source symlink bindings**, and **4 exact original dependency revisions**. All were unchanged through R6. The generated package lock is the genuine original resolver output, SHA256 20ff63ea1ea9bbb2e9c4389c1a993de8c1b125a1f575e5f28e4253fd8b7865ca. No module or original data type was replaced.

## Full evidence packets

All packets reside in the owned Mac1 directory:
`/Users/m1/builds/pinkha-next-255b921a/server-configuration-preservation-evidence`.

| Packet | Bytes | SHA256 | Members |
| --- | ---: | --- | ---: |
| original-component-baseline13-r3-catalyst.tar.gz | 138569130 | f1440ba9771f8a59814a3dcf50a7d55d71fce3ee47e3d9aecf06889ad3006b52 | 2021 |
| original-component-baseline13-r4-catalyst.tar.gz | 248696599 | 5514c6d69f5247c045e7a47dd4ccf04d8fb4d60752261fa3941dcfa869adf216 | 3648 |
| original-component-candidate13-r5-catalyst.tar.gz | 139566215 | fb7ee64aa87db101e2a0bcdd58e561f9b4211ef3745ab14c0f6a03d3abe892ce | 2013 |
| original-component-candidate14-r6-catalyst.tar.gz | 28607478 | d2330bdd99fbede34b948460c6ae28e5ddd40319dfc16938b205f032a70e91f3 | 464 |

Each packet's exact internal index is **manifest.json**. Its `files` map stores each regular member's byte count and SHA256 or each symlink's exact target. Every member was verified when sealed. There are no archive hardlinks or directory entries. The index itself is the one additional member. R6 includes full actual xcresult, native log, test tree, original-source inputs, the actual test bundle and original linked package/framework closure. All earlier failures are retained in their own full packets; their raw receipts are also published here.

See `native-acceptance.json`, `candidate14-native-r6-start.json`, `candidate14-native-r6-result.json`, `candidate14-native-r6-test-tree.json` and `candidate14-native-r6-packet.json` for exact source, command, process and runtime identities. The native process was reaped before sealing; no replay was used for the documentation commit.

## Qualification boundary

This accepts the bounded original storage component and its real filesystem behavior. **Original App, connection/authentication, public security-scoped document-picker, iPhone and iPad acceptance remain NOT_RUN.** The component compiles the single original Codable enum and storage source; the unchanged original protobuf/analytics extensions remain App source and are not compiled in this component.

Concurrent-reader assertions prove complete old-or-new bytes for the exercised Foundation replacement, not power-loss or crash durability. This does not establish a cross-process transaction between configuration files and UserDefaults. Original producers, middleware, SDK, Go, Journal, Heart and network-policy ownership remain untouched.
