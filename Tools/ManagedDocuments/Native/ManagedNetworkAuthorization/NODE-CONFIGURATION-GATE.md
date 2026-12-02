# Original NodeConf responsibility and generation gate

Status: SOURCE_ONLY_NOT_COMPILED. The selected method is
`TestManagedTreeNativeNodeConfigurationFences` in the original shared
`sync/commonspace/sync/objectsync` package. It is a separate cohort from the
qualified raw account/ACL delivery and retained-transport gates.

## Exact scope

The fixture initializes the original `nodeconf.New()` Service in the original
App together with actual random account and peer keys, the original secure
service, and typed public configuration Source/Store providers. The original
configuration-to-ring conversion assigns three responsible Tree nodes out of
four; the fixture never supplies a `NodeTypes`/`NodeIds` result or calls a private
service setter. All endpoints have a real NodeConf Service, including the secure
handshake's node classification.

The original configuration flow polls the fixture-owned Source at its explicitly
configured one-second interval, persists through the original Store interface,
and publishes through the original Service observer. Exact synthetic revisions
are inputs to that flow, not a claim of live coordinator authentication.

The test proves the responsible Tree exception using an account with no Space
ACL permission and an actual authenticated peer-key connection. A configured but
non-responsible Tree node, a different configured role, and a responsible legacy
node without the bilateral managed policy cannot receive managed root or body
bytes. Original full-sync request sending also uses this responsibility proof.

It then queues an actual native update behind an original encrypted marker,
removes the Tree role through a new configuration, and checks both current
denial and stale queued-permit refusal. Re-adding responsibility admits only a
fresh native permit. Another configuration change between real response batches
prevents later body delivery. The original ACL head remains unchanged throughout.

## Execution selection

Run only the new selector, from the original `sync` module with the original
four-module root workspace and qualified Go toolchain:

```sh
go test -race -mod=readonly -p=2 -count=1 -timeout=5m \
  -run '^TestManagedTreeNativeNodeConfigurationFences$' -v \
  ./commonspace/sync/objectsync
```

Before dispatch retain the exact source commit, all original source/dependency
hashes, selected toolchain, runner, stdout, exit and post-run unchanged-source
receipt. Root review precedes the one selected dispatch. The previously accepted
raw fence method and 19 retained-transport methods are not selected again.

## Limits

This is original local configuration responsibility and generation invalidation.
It is not live authenticated coordinator configuration delivery, consensus ACL
propagation, two SDK accounts on a deployed network, a real server rollout, or
three-application product acceptance. It uses no listener or public port, grants
no synthetic role through a mocked NodeConf, and changes no product policy
default. The native current-read handoff cannot recall bytes already admitted
before a later configuration update.
