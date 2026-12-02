# Original local any-sync network — PRO-02 source plan

**SOURCE_ONLY_NOT_DEPLOYED_NOT_NETWORK_QUALIFIED — 2026-12-02.**

This packet describes an isolated synthetic deployment using the original services and SDK. It is not a deployment receipt. During preparation no binary was downloaded, service started, namespace created, port opened, key generated, OS package installed, Apple job dispatched or data removed. Existing source, credentials, services, native products and failed receipts remain intact.

## 1. Minimum topology

Run six daemon processes: one authenticated MongoDB replica set member, one original coordinator, one original consensus service, and three original Tree nodes. The three Tree peers match the original shared library replication factor of three. Four actual SDK roles over three accounts (admin A, shared managed M for devices M1/M2, foreign F) belong to the separately reviewed live ACL fixture; their processes and authority are not service identities.

Managed attachment bytes are in the existing signed document tree. This gate therefore excludes filenode, Redis/RedisBloom, S3/MinIO/Garage, payment and push services. Tree S3 and archive features remain disabled. This does not qualify ordinary remote file-v2 storage, topology changes, or production network operation.

## 2. Exact inputs and compatibility boundary

| Input | Immutable pin | Role |
|---|---|---|
|Original Tree source|upstream v0.13.5 / 1a106249898493171fb704dc28f60a63036fee81; scoped candidate c5611f06d1df51473a1bf578c286485a09c0065b|Original server plus the reviewed managed stream-open fence; not compiled|
|Shared sync and SDK candidate|2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb|Published composition; production bytes unchanged from3bb; service composition not built|
|Shared sync tree|603508cac5616d980817fe7b2008f6749ffb15da|Original qualified transport/raw/NodeConf source; 3bb→2d production bytes unchanged|
|Embedded SDK tree|245680f986e8f19b41ea61202889c62255eff654|Same candidate; exact original public policy must be explicitly selected by the fixture|
|Original coordinator|v0.13.2 / 7948962800b7662dcf4ba0e224bf38fcc5e83877|Original coordinator and confapply packages|
|Original consensus|v0.13.3 / 9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5|Original consensus and Mongo transactions/change stream|
|Offline anyconf generator|any-sync-tools v0.6.1 / e7ed309323b77049625f0cb7c97b04686b3ede3a|Original network and account key generation only|
|Reference deployment|any-sync-dockercompose 960805aab318d45854f4cbd735fb28059d835573|Bootstrap order, key wiring and dependency reference; not executed|

The current node and consensus declare any-sync v0.13.6; coordinator and SDK declare v0.13.8. All original service modules require Go 1.26; SDK requires 1.26.2. These declarations are not a compatibility test. Use the already verified Linux amd64 Go 1.27.4 explicitly:

/home/ubuntu/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin/go

SHA-256: de0ae3e082ce7599eae4fb69fa2ef1e43b8f31ffd3fce62cdf81930aa9005050.

The retained /mnt/development/toolchains/go1.27.4/go/bin/go is an AArch64 Linux executable, not an amd64 toolchain. Its observed Exec format error is retained; do not replace it.

### Original build closure

Create one new external go.work for all seven original modules: native sync, heart, any, embedded SDK, plus node, coordinator and consensus. Pin the native aggregate to published 2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb. Do not edit their go.mod/go.sum or existing go.work. Select the same complete reviewed sync tree for every runtime/control binary and the fixture. Build these original packages:

| Binary | Original module | Package |
|---|---|---|
|any-sync-node|github.com/anyproto/any-sync-node|./cmd|
|any-sync-coordinator|github.com/anyproto/any-sync-coordinator|./cmd/coordinator|
|any-sync-confapply|github.com/anyproto/any-sync-coordinator|./cmd/confapply|
|any-sync-consensusnode|github.com/anyproto/any-sync-consensusnode|./cmd|

Use GOTOOLCHAIN=local, GOMAXPROCS=2 and build parallelism 1–2; existing GOPATH, module cache and Go cache stay at their verified ubuntu paths. Start dependency inspection offline. Capture the actual MVS graph, local replacement path/tree, module hashes, each binary's go version -m and SHA-256, and source/lock hashes before and after. If the original readonly graph requires missing dependencies/checksums, retain that exact result and perform a separately bounded original dependency acquisition. Never silently repair version conflicts or reuse a stock node binary as managed-qualified.

The official coordinator/consensus release archive digests in runtime-plan.json are provenance and fallback inventory only. They are not selected runtime binaries in this common-source composition. Offline anyconf can use its original pinned release because it is not a running protocol peer. The release's four inspected key-generation files are byte-identical to the same files at current upstream 9bfbcf756f538045b97ad53d1d1039fbe01bc6fd.

The root-published 2d52239 composition retains the original transport/raw/NodeConf evidence and actual SDK Peer2 acceptance: signed receipt + 4 MiB path and source offline/concurrent conflict. Exact comparison with3bb changes only three test files under sync/heart/any; SDK tree and production bytes are unchanged. It does not qualify the unbuilt node/coordinator/consensus module graph or native StartBound ABI.

## 3. Tree-only loopback topology

All four fixture SDKs explicitly set P2P.Enabled=false, LocalDiscovery=false and Global.Enabled=false using the existing public configuration. Exact original p2pServer.Run returns before starting a listener when the feature is disabled. Original configured-node pools, coordinator and consensus remain available. The fixture therefore exercises actual Tree-backed delivery with outbound SDK clients, not direct peer discovery. The separately passed direct-peer cohort remains distinct.

No network namespace, host route/firewall change, SDK listener patch or public exposure is needed. Before fixture execution, require original SDK status to report no listener and the expected disabled discovery settings. If a listener or external destination appears, stop that fixture instead of silently changing topology.

All daemon listener and advertised addresses are 127.0.0.1:

| Role | TCP | QUIC UDP | Control HTTP | Metrics HTTP | Original account file |
|---|---:|---:|---:|---:|---|
|Tree 1|4430|5430|18401|19401|account0.yml|
|Tree 2|4431|5431|18402|19402|account1.yml|
|Tree 3|4432|5432|18403|19403|account2.yml|
|Coordinator|4830|5830|—|19404|account3.yml|
|Consensus|4530|5530|—|19405|account4.yml|
|MongoDB|27017|—|same DB socket|—|separate DB users|

Unset ANYPROF; original main programs otherwise allow an extra pprof listener. Every original optional control/metrics address must be explicitly loopback or disabled through its original configuration. Do not copy sample wildcard defaults. Original native TLS, signed peer/account proof and ACL checks remain in force; localhost exposure is not an authorization proof.

## 4. Private directories and original generated authority

Proposed root, not yet populated:

/mnt/development/runtime/pro02-managed-network-live-20261202

Use existing ubuntu, fresh 0700 directories and private 0600 files. Tree network stores and legacy/any-store data remain separate under data/tree-N; choose original anyStoreSynchronous: full. Mongo data stays under data/mongo. Runtime-plan.json lists every path.

Use original anyconf only, in a private directory. The following is an unexecuted recipe:

~~~text
anyconf create-network --output network-origin.yml --account network-authority.yml --address 127.0.0.1:4830
anyconf generate-nodes --t tree --t tree --t tree --t coordinator --t consensus   --addresses 127.0.0.1:4430 --addresses 127.0.0.1:4431 --addresses 127.0.0.1:4432   --addresses 127.0.0.1:4830 --addresses 127.0.0.1:4530
~~~

Follow the original compose init operation: carry the network ID generated by create-network into the generated node configuration; assign the same generated network signing authority to the coordinator and consensus account entries while retaining their original independently generated peer keys/peer IDs. This five-role plan uses account indices 3 and 4, not the six-role compose example's consensus index 5. Add the matching loopback QUIC routes through the original NodeConf schema. Retain the original generated inputs privately for reproducibility.

The original generator writes with os.ModePerm. umask 077 alone results in owner-executable configuration files; explicitly set only the enumerated new private files to 0600 after generation. No recursive permission change to other paths. Never print signing keys, passwords, tokens, seed words, complete private YAML or raw command environments. Do not put private configs in Git or the public evidence archive.

The generator any-sync-network create was inspected but not chosen: it always adds a file service and has wildcard metric/control defaults. No replacement key generator, fake coordinator or fabricated native ACL authority is introduced.

## 5. Authenticated MongoDB replica set

### Original support

Coordinator db.Init and consensus db.Run both call the original Mongo driver's ApplyURI(config.Connect). Their existing configuration structs expose the connection URI and database. Authenticated SCRAM-SHA-256 replica-set URIs therefore need no service-source edit. Consensus creates its collections, runs actual transactions and watches the log collection; coordinator's transaction helper uses majority read concern and original retry semantics.

Choose MongoDB 8.0.38 for Ubuntu 24.04 x86_64. This is an explicit deployment deviation: the reference compose pins Mongo 7.0.28, while Mongo 7's native Ubuntu tarball support does not include Noble. Exact official Mongo 8 source/asset digest is in runtime-plan.json. Real service/transaction acceptance must establish this composition; documentation is not a compatibility PASS.

The verified host has core compiler/OpenSSL/curl/lzma/LDAP/Kerberos/SASL runtime packages. Documented packages libsasl2-modules and libsasl2-modules-gssapi-mit are absent. No OS install is authorized by this plan. Inspect the downloaded binary's actual dynamic requirements; stop on a concrete unresolved dependency.

### Fresh authenticated bootstrap

Use one replica-set member named pro02_managed_rs, member hostname localhost:27017, bindIp 127.0.0.1, WiredTiger cache 0.5 GiB. Do not disable Mongo's hostname validation. Start with authorization and a fresh private member keyfile already enabled. The original documented localhost exception may initialize only this empty, newly owned replica set and create its first administrator. After that, authenticate and create service users. Never start an existing database in noauth mode.

Generate synthetic private credentials on the approved host, never through tool arguments. Use a fresh cryptographic keyfile of Mongo's supported length, owner-only 0400, and random service passwords retained only in private 0600 configs. Do not put passwords in process arguments or environment dumps. A protected script can read them from the private directory and pass them to mongosh internally without logging.

Keep Mongo provisioning authority separate from the fixture's real native account/ACL administrator. Proposed DB users:

| User | Authentication DB | Initial role | Use |
|---|---|---|---|
|pro02_bootstrap|admin|userAdminAnyDatabase + clusterAdmin|Private provisioning and replica-set status only|
|pro02_coordinator|pro02_managed_coordinator|readWrite on that DB only|Original confapply and coordinator|
|pro02_consensus|pro02_managed_consensus|readWrite on that DB only|Original consensus transactions and stream|
|pro02_probe|pro02_managed_bootstrap_probe|readWrite on that DB only|Independent transaction/auth readiness|

Private service URI pattern (placeholders only):

~~~text
mongodb://<encoded-user>:<encoded-password>@localhost:27017/<service-db>?replicaSet=pro02_managed_rs&authSource=<service-db>&authMechanism=SCRAM-SHA-256&w=majority
~~~

Validate authenticated primary readiness, a real majority transaction that commits exact test records, an aborted transaction that leaves none, unauthenticated read/write rejection, and cross-service database rejection. Require the original consensus change stream and migrations to start. If a narrowly scoped DB role lacks a required action, retain the exact native error and review that specific role; never fall back to noauth or broadly grant privileges to hide a failure.

## 6. Original bootstrap and runtime readiness

1. Finish the exact source/module/binary/dependency receipt and fresh resource/ownership checks.
2. Establish original private configuration/key custody and prove exact loopback-only daemon endpoints.
3. Start and validate the authenticated one-member Mongo replica set as above.
4. Run original any-sync-confapply with the coordinator's private config and generated network configuration, using -e to retain the actual database-assigned configuration ID and epoch. Never use -force. The original confapply declares -v but does not implement an early version exit; do not invoke it as a harmless version probe.
5. Start coordinator, consensus, then the three Tree processes on exact loopback endpoints. Preserve original transport TLS and signed peer/account checks.
6. Read the actual coordinator-served network ID, configuration ID, epoch and exact peer-role ring. Create the public client YAML from that served configuration, not a stale generator ID that background refresh would replace.
7. Admit the separately reviewed live ACL fixture only when all exact service identities/endpoints, source hashes, policy selections and DB requirements pass.

Only the complete reviewed Tree code and SDK fixture may opt in to pinkha-managed-read-acl-v1. The product default remains off. Coordinator/consensus are not raw Tree-content serving peers and keep the advertisement off. A protocol claim is not remote code attestation, and configuration alone is not ACL acceptance.

## 7. Fixture contract and receipt

Require PINKHA_MANAGED_ACL_CLIENT_CONFIG and PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256 for the original public NodeConf, plus PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT and PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256 for the exact deployment receipt, and PINKHA_MANAGED_ACL_EVIDENCE_DIR for private synthetic native data and sanitized failure custody. The receipt must bind source pins, each original executable/hash/module graph, actual network/configuration ID/epoch, all five generated service peer IDs/roles/addresses, the fixture's explicit disabled P2P/local/global settings, private-policy selection and readiness results.

Do not pass server signing keys or Mongo passwords to the fixture. Use original SDK account/ACL operations for four real fixture roles over three accounts: A, M shared by M1/M2, and F. Never mutate an ACL in Mongo to manufacture acceptance. This live fixture must independently demonstrate actual Tree-backed delivery. It makes no direct-peer live-network claim. At revocation, wait for the actual signed ACL frontier at every serving instance before claiming denial. Missing configuration, no listening coordinator, a skip or a lazy offline open cannot count as live network PASS.

## 8. Capacity, custody and owner-only stop

Initial parent observation was 26,090,057,728 free disk bytes and 14,159,612 KiB MemAvailable, no observed original services/expected ports, and no Docker CLI. Those are historical observations, not startup admission.

Plan about 6 GiB incremental disk, 4 GiB runtime RAM and up to 2 GiB transient Go build RAM. These are estimates pending actual binary/process measurements. Use one serial Go producer with 1–2 jobs. The five listed upstream binary archives total 288,655,507 bytes if all are acquired; coordinator/consensus archives are optional inventory because the selected services are built from source. The three selected Mongo/mongosh/anyconf archives total 243,282,157 bytes, plus exact source/dependency downloads.

Record PID, UID, start ticks, executable digest, exact config path and bound endpoints for every owned process. On stop, drain fixture SDK owners, then stop only proven-owned Tree/consensus/coordinator processes gracefully, and Mongo last. Wait for actual exits/checkpoints. No kill-by-name, foreign process action, service registration, global firewall/limit change or automatic data deletion.

Retain failed private native/DB journals and sanitized receipts. Keep secret-bearing config/credential material outside public packets and encrypted development artifact uploads. Archive closed eligible nonsecret evidence through the existing helper only when its shared quota permits; prior quota failures are not a reason to repeat unchanged uploads or remove local evidence.

## Primary source references

Exact file URLs, byte hashes and Git blob witnesses are in source-witnesses.json. Principal references:

- https://github.com/anyproto/any-sync-coordinator/tree/7948962800b7662dcf4ba0e224bf38fcc5e83877
- https://github.com/anyproto/any-sync-consensusnode/tree/9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5
- https://github.com/anyproto/any-sync-tools/tree/e7ed309323b77049625f0cb7c97b04686b3ede3a
- https://github.com/anyproto/any-sync-dockercompose/tree/960805aab318d45854f4cbd735fb28059d835573
- https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-on-ubuntu-tarball/
- https://www.mongodb.com/docs/v7.0/tutorial/install-mongodb-on-ubuntu-tarball/
- https://www.mongodb.com/docs/v8.0/tutorial/deploy-replica-set-with-keyfile-access-control/
- https://www.mongodb.com/docs/drivers/go/v1.x/fundamentals/connections/connection-guide/
