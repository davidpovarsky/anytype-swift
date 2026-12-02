# Original live-bootstrap helper compile evidence

R2 compiled successfully from exact source 1aca7e40b6ed01cefdaf3501d921ed407c32f46b. The actual Go build exited 0 in 10.282 seconds; Go version metadata, ELF64 amd64 inspection and ldd also passed. This gate never executed the helper or started a service, database, account or key operation.

The resulting helper is retained at the exact absolute path in index.json, outside Git: 45,114,757 bytes, Ubuntu UID 1000, mode 0700, SHA-256 c31aaddd3e0063572c07acbbb511e6d98de6bc909f4247683a67f6776f89a2c1. Its required bootstrap receipt has contract pinkha-live-bootstrap-helper-build-v1, state built_not_runtime_qualified, and SHA-256 b372279b1b1e7c16cd971115183707dd450458f6c2da9b63bd7dc6017b480c09.

## Retained actual failure

R1 compiled exact fb0bf7e5a952c1e230c0d0d1a17bcca42717d405 once and failed because the pinned original rpc.StreamConfig has no TimeoutMilliseconds field. The complete input, compiler refusal, source proof and runner remain in the R1 packet. No binary or successful receipt was produced by that attempt.

The reviewed source successor removed only the obsolete Go assignment and matching strict-YAML key. Original transport and finite request timeouts remained. No original library, module manifest or dependency was changed to make the helper compile.

## Original source and module closure

Both attempts used original Go 1.27.4, GOPROXY=off, GOSUMDB enabled, readonly module mode, two workers and a 2 GiB Go memory target. The unchanged seven-module workspace selected 775 modules. All original compiler bodies/modes and all 16 source/workspace lock files matched the retained service result 12e0c0c9 before and after each attempt.

Only 227 absent GoModSum metadata fields were completed, each from the exact retained 85f7dd94 workspace checksum file; module identities, versions, replacements and existing checksums remained unchanged. Complete receipts and the normalized graph are in each packet.

The initial R2 preparation input draft is preserved alongside its corrected pre-dispatch metadata. The correction replaced a carried-forward R1 Cherri-process note with the actual empty R2 compiler/service snapshot; source, runner, graph and measured resources were unchanged.

## Packet contents

Each closed ZIP includes its full frozen helper source, reviewed README and source inputs, exact runner, original verifier and service receipt, input hashes, source/lock snapshots, actual module graph, command logs and result. R2 also contains the successful required helper receipt and owned-process drain readback. All member hashes and CRCs were verified when sealed.

The 45 MB helper binary is retained separately at its receipted Google path; these are small evidence packets. Neither packet contains generated runtime credentials or a runtime deployment. Original operational bootstrap/source worktrees and service artifact modes were not changed by this evidence commit.

First runtime preparation, authenticated Mongo readiness, original network service startup and the live ACL test remain separately owned gates. Compile success does not qualify them.
