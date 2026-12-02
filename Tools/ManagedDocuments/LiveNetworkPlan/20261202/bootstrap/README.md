# Original live network bootstrap — source candidate v1

**SOURCE_ONLY_NOT_COMPILED_NOT_EXECUTED.** This addition prepares a concrete controller for the reviewed synthetic deployment. No helper build, daemon start, network key generation, Mongo initialization, original confapply invocation or ACL test was performed while authoring it.

The new files belong only to the bootstrap subdirectory. Original plan/producer, service source, existing credentials, shared native products and application code remain outside this change.

## Authority and exact inputs

The immutable parent is 2ac6ed4ce7114d67755c3f1872c1a7daaa58e0d0. The producer's later actual binary receipt is:

/mnt/development/projects/pro02-managed-network-services-20261202/evidence/result-build-online.json

SHA-256: 12e0c0c9805ea9ea53e1ffc0cdc626ef23a31b04844edb1872091a2ec4fb90a7.

source-inputs.json records the actual four service executable digests, the original anyconf/Mongo/mongosh digests, source pins and shared module closure. This is a build receipt, not runtime/network acceptance.

| Boundary | Original implementation reused |
|---|---|
|Network and peer keys|any-sync-tools e7ed309, original anyconf create-network and generate-nodes|
|Network publication|coordinator 794896, original cmd/confapply and nodeconfsource.Add|
|Readiness account|Original create-network's otherwise unused peer key, decoded by coordinator/account and accountdata; it never impersonates one of the five live services|
|Served configuration|Original coordinatorclient's authenticated peer/network check, nodeconfsource.GetLast conversion, nodeconf.Service/store, peerservice/pool/SecureService and transports|
|Mongo wire protocol|The original services' go.mongodb.org/mongo-driver v1.17.9 from their unchanged seven-module workspace|
|Service identities/ACL|Original daemons and later original SDK fixture; this helper never constructs an ACL record, installs membership or opens a document SDK|

The control client has no configured listener, no document store, no mock NodeConf and no test account service. Its original connection pool and nodeconf store are scoped to the private readiness directory and awaited on close.

The versioned Tree policy remains an explicit per-instance claim. Only the three reviewed Tree binaries advertise it. Coordinator, consensus, readiness client and ordinary product defaults keep it off. A policy claim is not remote code attestation.

The original `secure.requireClientAuth: false` setting is preserved. In pinned shared source 2d52239, `sync/net/secureservice/secureservice.go` selects strict inbound account verification when **either** that flag is true **or** the local peer has any configured native node role. Every one of this deployment's five service peers is checked against its original generated role, so all five still require `SignedPeerIds`; false does not disable their account verification or TLS. Configured-node outbound checks and the original signature over the two authenticated peer IDs remain mandatory. The original 5807 source has the same node-role rule; official compose 960805 templates omit the flag and therefore use the same false default. TLS peer-key proof, managed connection-policy proof and current ACL admission are separate requirements and are not replaced by this flag.

## Corrections to the retained plan

The original plan is deliberately unchanged. These findings are applied only here:

1. Original confapply **-e means enable**, not export. It prints its actual assigned configuration ID and epoch. The controller retains that bounded result and independently obtains the complete public YAML through the authenticated coordinator RPC.
2. LIVE-ACL a173 consumes **contract: pinkha-managed-live-acl-deployment-v1**. The controller emits that exact field, rather than the plan's requiredFields entry named schema.
3. The current original logger.Config uses levels and format; the old example YAML's namedLevels is not accepted by this helper's strict original config decoder.
4. The acquired mongosh is retained as a pinned inventory/runtime binary, but this helper does not invoke it. Original mongosh 2.14.3 writes user-scoped logging/configuration beneath the real home directory. The helper instead uses the same original Mongo driver already used by both services. It does not repurpose HOME, change a user's shell configuration or install another database client.
5. Pinned native 2d52239 `sync/net/rpc/drpcconfig.go` defines only `MaxMsgSizeMb` in `StreamConfig`. The helper-build R1 compiler refusal exposed an obsolete `TimeoutMilliseconds` assignment. Both that assignment and the old template's `timeoutMilliseconds` YAML key are removed; the latter would also be rejected by the strict original decoder. The original Yamux/QUIC timeouts and finite request context remain in force. R1 is retained as an actual compile failure; this source correction does not claim a successful rebuild or runtime result.

## New files

- bootstrap_original_network.py: fixed-scope two-stage controller, original input verifier, subprocess custody, bounded readiness and owned shutdown.
- bootstrap_probe.go: private input loader, original typed YAML validation/key wiring, finite Mongo provisioning/readiness, and actual coordinator configuration read.
- source-inputs.json: immutable source/binary/plan digests and qualification boundaries.
- README.md: invocation and evidence contract.

There is no go.mod, replacement module, dependency download or private crypto/parser implementation. The helper is a standalone command source that must be built separately against the exact original seven-module workspace. That future build is not performed by the controller.

## Source and helper gate before any runtime work

The controller:

- Requires the existing ubuntu user, fixed Linux runtime root, non-symlink owned private paths, 6 GiB available disk and 4 GiB currently available RAM.
- Reuses the hash-pinned original producer's read-only source_state verifier for every original compiler input/body/mode and all 16 original locks.
- Requires the unchanged actual service build receipt, common workspace hashes, each binary's ELF/size/digest, retained build/version-m/ldd logs and official archive hashes.
- Requires a separately reviewed helper binary/receipt with exact source, compiler, original source closure and workspace hashes.
- Checks every intended fixed listener is free before creating the private runtime. It never displaces another service.

The actual read-only intake observed the four original service outputs as Ubuntu-owned files with mode 0775 inside their same-owner, non-symlink `bin` directory with mode 02700. Their original modes are retained. Only these four fixed source-product paths may carry the group-write bit, and only while their immediate parent grants no group or other access; exact size, SHA-256, regular-file kind, owner, executable bit, no world-write and ELF platform checks still apply. Acquired archive executables remain under the strict check. All helper and runtime executables also retain the original strict no-group/world-write guard. Stage 1 copies each reviewed input into a fresh private runtime binary, sets that new copy to 0700 and rechecks its full digest before any invocation. The two retained read-only audit refusals—unwritable original parent, then the original source-file mode—are preflight outcomes, not failed service starts.

The future helper producer must use the already verified Go 1.27.4 and original external workspace:

~~~text
GOTOOLCHAIN=local
GOPATH=/home/ubuntu/go
GOMODCACHE=/home/ubuntu/go/pkg/mod
GOCACHE=/home/ubuntu/.cache/go-build
GOWORK=/mnt/development/projects/pro02-managed-network-services-20261202/live-original.go.work
GOFLAGS=-mod=readonly
~~~

From the original coordinator module, build the exact absolute bootstrap_probe.go source to a new, separately owned helper output. Do not edit the original producer, source/module files or go.work.sum. The root/producer owner decides and runs that build after source review. Capture normal build log, go version -m, ELF/ldd, source/lock before/after and actual binary digest.

The helper-build receipt must contain:

~~~json
{
  "contract": "pinkha-live-bootstrap-helper-build-v1",
  "state": "built_not_runtime_qualified",
  "sourceSHA256": "<exact bootstrap_probe.go>",
  "workspaceSHA256": "<actual unchanged seven-module workspace>",
  "workspaceSumSHA256": "<actual unchanged workspace sum>",
  "originalSourceState": "<complete object matching result-build-online.json sourceAfter>",
  "goBinarySHA256": "<pinned Go executable>",
  "buildExitCode": 0,
  "binary": "<absolute helper path>",
  "binaryBytes": 0,
  "binarySHA256": "<actual helper executable>",
  "buildLog": {"path": "<actual log>", "sha256": "<actual hash>", "exitCode": 0},
  "versionM": {"path": "<actual log>", "sha256": "<actual hash>", "exitCode": 0},
  "ldd": {"path": "<actual log>", "sha256": "<actual hash>", "exitCode": 0}
}
~~~

The placeholders describe a schema; no such successful receipt is fabricated in this source packet. In the actual receipt originalSourceState is an object and binaryBytes is the observed positive size.

## Two explicit stages

Commands below are future operator inputs, **not executed commands**. The probe and receipt arguments contain public paths/hashes only.

~~~text
python3 bootstrap_original_network.py audit

python3 bootstrap_original_network.py prepare \
  --probe <reviewed-helper-binary> \
  --probe-receipt <reviewed-helper-receipt.json> \
  --probe-receipt-sha256 <reviewed-receipt-sha256>

python3 bootstrap_original_network.py services \
  --probe <same-reviewed-helper-binary> \
  --probe-receipt <same-reviewed-helper-receipt.json> \
  --probe-receipt-sha256 <same-reviewed-receipt-sha256>
~~~

### Stage 1: private original configs and authenticated Mongo

The root is fixed to /mnt/development/projects/pro02-managed-network-live-runtime-20261202. It must not already exist. Its existing parent must be writable by ubuntu; the controller does not escalate, chown an existing path or weaken permissions.

Create only owned 0700 directories, exact original executable copies and private 0600 files. Mongo's fresh supported-length keyfile is 0400. Fresh synthetic passwords/keyfile use host randomness and never enter argv, environment, Git or public diagnostics.

Run original anyconf create-network, then generate-nodes for exactly three Tree roles, coordinator and consensus. Retain the original generated files privately. Keep each generated peer key/ID; following original compose, copy only the original network signing key to account3 coordinator and account4 consensus. Add the reviewed loopback QUIC addresses through original NodeConf types. Strictly decode all resulting service YAML using the actual service config structs. Explicitly chmod only the enumerated newly generated files because original anyconf uses ModePerm.

Original anyconf e7ed309 `anyconf/cmd/generatenodes.go` assigns `nodes.yml` its nonempty `Id` using the original `bson.NewObjectId().Hex()` before serialization. The helper retains and checks that original ID. No bootstrap-generated replacement ID is supplied to satisfy the pre-confapply ring check.

Start one Mongo 8.0.38 process with authorization and keyfile already enabled, bind 127.0.0.1:27017, no Unix socket and replica set pro02_managed_rs. The member hostname is localhost:27017; no hostname-validation bypass. The documented localhost exception initializes this fresh empty set and creates the first administrator once. AlreadyInitialized or an existing-user condition is a failure, never a noauth or retry path.

The bootstrap user has only the planned userAdminAnyDatabase and clusterAdmin roles. Coordinator, consensus and probe users each receive readWrite only on their distinct planned database. The helper authenticates, verifies the exact returned user roles and single primary, and proves:

- Exact readback of two documents committed in one majority transaction.
- Absence of an inserted document after transaction abort.
- Actual original Mongo change stream delivery.
- Unauthenticated read and write denial with native authorization code 13.
- Coordinator-to-consensus and consensus-to-coordinator read and write denial with code 13.

Success leaves **only authenticated Mongo running**, with state mongo_ready_services_not_started. No five-service or ACL acceptance is claimed.

### Stage 2: original services and coordinator-served config

Recheck source/helper/binary closure, exact private-input digests/modes, Mongo PID identity/readiness and all remaining free ports. Run original confapply once with the private coordinator URI/config and original generated network YAML, using -c/-n/-e. No -force, direct nodeConf insert or synthesized assignment.

A fresh network must produce one actual 24-hex configuration ID and epoch 1. Retain that result. Start coordinator, consensus, Tree 1, Tree 2 and Tree 3 in order; require each exact owned process's intended TCP/QUIC/metrics/control listeners and original app-start event. Original periodic configuration refresh uses its existing per-instance setting of two seconds.

The short-lived original control app then fetches the full served NodeConf. The original coordinator client validates the server's network signing identity. The helper joins the actual assigned ID/epoch, exact five generated peer IDs/roles and exact ordered loopback addresses. Only this actual response becomes evidence/client.yml.

All default policy/ACL/transport validation remains in the original services. This stage does not create a fixture account or Space and does not run the live grant/revoke test.

## Process custody, logs and failure

The original executable runs as the direct child of a small owned Python log/custody wrapper. Receipts bind its actual PID, Linux start ticks, UID, executable SHA-256, exact command line and private config digest. A consumed one-shot launch intent prevents duplicate role starts.

No raw original stdout/stderr is persisted. Finite CLI calls retain exit code, byte counts and output hashes; only the exact public confapply ID/epoch is extracted. Daemon logs retain allowlisted fixed event labels and per-line hashes/lengths. Unknown diagnostics—including native URI errors—are marked redacted. No secret-bearing error is stringified into public output. The original private DB, generated identity files and exact configuration remain available for authorized failure diagnosis.

For a nonzero helper result, the controller also preserves its deliberately public failure envelope before refusing the stage: exact contract, `state: failed`, one of the helper's fixed reviewed stage labels, and an optional signed 32-bit native error code. A panic may omit that code. The decoder admits at most 4 KiB, rejects duplicate or extra fields and unknown stages, and reconstructs only the allowed fields; arbitrary error text and raw output remain absent. This does not make a nonzero exit successful.

Every finite command receipt records `timedOut`. Once a deadline expires, the controller signals only its exact child and waits at most ten seconds for termination. Even a resulting exit code 0 remains a failed, retained operation; no later stage or replay is authorized. If termination remains pending, the retained timeout receipt says so explicitly. These are source-level failure-custody corrections, not executed fault-injection results.

All fixed listener ports must be exact IPv4 loopback sockets belonging to the recorded process. Extra TCP listeners are refused. Original QUIC outbound clients may also create ephemeral UDP sockets; those are not misrepresented as configured public listeners.

Any uncertain/failed mutation leaves failed_retained, the original files/process records and sanitized failure receipt. There is no automatic stage replay, service restart, force apply, data deletion or credentials rewrite. Missing scope/permissions/ABI or an unexpected Mongo error blocks the stage without broadening roles.

For inspection and explicit owned shutdown:

~~~text
python3 bootstrap_original_network.py status
python3 bootstrap_original_network.py stop
~~~

Shutdown sends SIGTERM using Linux pidfd only after exact UID/start ticks/executable/argv/config verification. Order is Trees, consensus, coordinator, Mongo last. It waits within a finite grace period and never uses process-name kill, PID-only signal, SIGKILL fallback or deletion. A changed process identity is a refusal.

## Public fixture inputs

The ready receipt has contract pinkha-managed-live-acl-deployment-v1 and state ready_for_acceptance. It carries the actual served network/configuration ID/epoch, exact binary/source pins, all five live process identities, Mongo readiness and explicitly false liveACLAcceptance/threeApplicationAcceptance. It is a deployment readiness record, not a test PASS.

The controller writes evidence/fixture-inputs.json with exactly the five names consumed by LIVE-ACL a173:

| Name | Value |
|---|---|
|PINKHA_MANAGED_ACL_CLIENT_CONFIG|Absolute actual served client.yml path|
|PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256|Observed file hash|
|PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT|Absolute deployment.json path|
|PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256|Observed receipt hash|
|PINKHA_MANAGED_ACL_EVIDENCE_DIR|Owned private native-acl directory|

The future separately reviewed test must still check process liveness, exact hashes and SDK P2P/local/global disabled. No test is launched here, no staging/production fallback is supplied, and no server keys or Mongo credentials are passed to the fixture.

## Acceptance remaining

This packet has source review/formatting only. Required subsequent gates are the actual helper compile/receipt, stage-1 authenticated Mongo readiness, stage-2 original service/served-nodeconf readiness, and the separately owned real Tree-backed live ACL scenario. Existing transport, raw ACL, NodeConf, direct SDK peer and native StartBound cohorts retain their own exact input pins; none is relabeled as this deployment.


## Strict fixture-v1 receipt correction — 2026-12-02

The first actual live-fixture invocation at 06:09 UTC reached the original
strict JSON decoder and failed before an SDK owner or native run directory
was created. The retained full deployment.json at the first deployment is
SHA-256 68a0f02ca68af6dae83eba5ad24e922803df0c0a72bd82c91b2a9b056569c01a.
It contains eleven custody fields beyond the original fixture's fourteen
top-level fields, and two custody fields beyond each node's six fields.
The original decoder correctly refused its first unknown field,
controllerSHA256. The failure is retained; it is not an ACL test pass or
a failure of the deployed original services.

The producer now writes full custody to deployment-custody.json under
the explicit pinkha-original-network-deployment-custody-v1 contract.
Its deployment.json is the pure, closed fourteen/six-field projection for
the unchanged original fixture contract. The full sidecar retains process
UID/configuration hashes, Mongo process identity, controller/helper/build
identity, policy settings and qualification boundaries.

The fixture_deployment_projection function admits only the exact known
custody shape. It preserves every fixture field and node value; it does not
infer, replace, or update source pins, network identity, configuration, epoch,
process identity, hash, or readiness. It invokes no native/runtime operation
and does not weaken the fixture's strict JSON admission.

An already running deployment must NOT rerun prepare, services, confapply,
or any helper to obtain this projection. A separate, explicitly reviewed
export can load the retained full receipt at its exact hash and write the
projection plus a custody-link sidecar in a new evidence directory.
That exporter must recheck current owned process identities and the existing
state/client/served-receipt hashes before and after. It must retain the
original runtime state and receipt bytes unchanged. The exact compiled test
binary can then be selected once against the corrected input; its original
source and all dependency/producer evidence remain unchanged.
