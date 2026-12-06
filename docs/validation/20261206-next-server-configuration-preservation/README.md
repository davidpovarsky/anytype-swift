# Original server-configuration preservation — frozen baseline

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

Baseline native: NOT_RUN at publication. App/connection/security-scoped document-picker/iPhone/iPad: NOT_RUN. No migration suite or producer suite is rerun, and no power-loss/crash-durability or cross-process selection atomicity is claimed.
