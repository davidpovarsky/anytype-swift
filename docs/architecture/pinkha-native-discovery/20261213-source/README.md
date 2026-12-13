# Native local discovery: exact source map for Pinkha

Date: 2026-12-13. Reviewer: Noga. Parent conversation: conv-49d39a71127443fc99200a3cd6820598.

## Result and limits

The current combined Heart/Any library contains a real raw mDNS implementation for Any. It is not accurate to describe all current iOS local discovery as the declared Heart Bonjour route.

The App source is c821f0c60a640cb2f6e8771919edcc700461caa9. The selected artifact is verified-unified-v1, with PINKHA_NATIVE_T2_AUTHORIZED_READ_V1=1. Its source manifest is 49d16088d17372efa88a26c6415013e65fdc6dd8932331bf42c606fa81d73b35. A read-only Git comparison recovered all 5,133 manifest files, totaling 92,867,688 bytes, at native source commit 75d80ae8e6246b8313dbf5f10270a7a621618efe, tree 060aa5e3f2138c8bafa349799d165ee8b929e137. Every byte-count/SHA256 pair matches. This is a source readback, not a new compiler, device, packet-capture, LAN, or release acceptance.

No App source, live SDK, entitlement, provisioning profile, Global P2P setting, or simulator was changed by this investigation. The multicast release gate remains required. The future task is a real iOS discovery-driver bridge, followed by native and physical-device LAN acceptance.

## Binary-to-source chain

The original assembly receipt is tracked in App c821 at:

`docs/pinkha-wave3/20261130-t5-current49d-capability/originals/native-assemble/receipt.original.json`

It is 354,352 bytes, SHA256 50c5c1ab53d41f666520796222fd2703009aef226a3c4e6d40d16205f8c3871d. Its sourceManifestSHA256 is the exact 49d manifest above. Its two native inputs match Shira's later 19-file copy receipt:

| Slice | Lib bytes | SHA256 |
| --- | ---: | --- |
| iOS simulator | 361,836,848 | 579a45cb5334cdc51c36a1937edff7bbdd55ee422d056e28badc16ca6dae3624 |
| iOS device | 361,799,328 | 63813d1951fd74877be89f61d4ab6e71b66abf4d6cab2147b14a0deacf4f4dc3 |

The original native source manifest is tracked at `Tools/AnyEngineValidation/w3_current_heart_native_hosted_20261129/inputs/current-manifest.json`, 890,148 bytes, Git blob 40bbd57bb9587c70c25914544069db426e2b517c. Its previous sourcePins are explicitly historical base provenance; they are not used as a substitute for the complete 49d file manifest.

The read-only native repository used here is `/mnt/development/projects/pro02-native-network-20261201`. The current worktree has later changes; the final complete comparison reads Git commit 75d80ae8 directly. No later worktree changes were adopted.

## Current routes

| Route | Actual source behavior | Service / address / port |
| --- | --- | --- |
| Heart, native provider installed | Swift DNSServiceRegister, DNSServiceBrowse, DNSServiceResolve, DNSServiceGetAddrInfo. System DNS-SD performs registration and discovery. Swift consumes IPv4 addresses and the resolved runtime port. | `_anytype._tcp.local.`; observer peer ID is the instance name; SRV port is supplied by the running Heart listener. |
| Heart, no native provider | Original anyproto zeroconf fallback uses UDP multicast sockets and joins mDNS groups. | IPv4 `224.0.0.251:5353`; IPv6 `[ff02::fb]:5353`. Service remains `_anytype._tcp`. |
| Any in the selected combined library | SDK Discovery.Init uses the installed DriverFactory when present, otherwise dnssdDriver. The complete 49d non-test Go source contains no SetDriverFactory call; the only occurrence is the public setter definition. The two compiled gomobile wrappers do not install one, and Swift c821 only installs Heart's ServiceSetDiscoveryProxy. | Original brutella/dnssd driver; `_any._tcp.local.`; raw UDP multicast on both groups above, port 5353. |
| Peer data after discovery | Original secure peer transports carry the subsequent peer handshake and synchronization on unicast connections. Heart binds TCP/yamux and UDP/QUIC on one selected port. Any's advertised local port is its QUIC listener port; the original service type nevertheless remains `_any._tcp`. | Selected at runtime, not fixed to 5353. Reuse a saved/configured port when available or select an available port. The actual number must be obtained from the running instance. |

The multicast groups above are literal constants in the original implementations, not fixture values. No fixed peer data port has been inferred from tests. In particular, a fixture port such as 62655 is not a product port.

### Messages

mDNS/DNS-SD carries service discovery records and queries: PTR service-instance enumeration, SRV target and runtime service port, A/AAAA address records, and the protocol's TXT records. The application announcements examined here supply no document contents or credentials as TXT data. The original libraries also implement probing, announcement, query response, expiration and goodbye behavior. This is local-link multicast discovery, not a claim that document synchronization itself is sent to a multicast group.

After discovery, the original SpaceExchangeV2 protocol exchanges a nonce, padded membership tokens/proofs and local peer-address information over the secure peer connection. Original authorization and synchronization then govern access to the shared data. This is distinct from the mDNS discovery payload. The examined discovery implementations do not use IPv4 broadcast address 255.255.255.255.

## Why Any does not use the existing Heart adapter

The original build packages include `github.com/anyproto/any/mobile/android`, built with gomobile for Apple. Despite the directory name, this is the actual iOS binding entry. The separate `mobile/ios` C-archive wrapper is not the selected gomobile package.

The exact two production entry files are:

- `any/mobile/android/mobile.go`: 5,455 bytes, SHA256 5b79bbb5cce7de5f820203604327d9d391bae989233d1aff4d899f9f1707ebc9.
- `any/mobile/android/network_binding.go`: 1,137 bytes, SHA256 6850eb04ff0ae46c7a14da7495047d1f58aa399964d8baf97aa74ec4ef7c3e21.

They construct embedded.Options without a LocalDiscovery value or native driver. `any/internal/embedded/embedded.go` forwards the nil LocalDiscovery into the original config. The platform default in `any/internal/config/local_discovery.go` disables implicit discovery only for managed macOS (runtime.GOOS == "darwin"); iOS follows the enabled default. The exact `any/internal/server/sdk.go` forwards that resolved boolean to the SDK and does not set SDK Headless=true. WebUI.Enabled=false in the embedded wrapper only controls the HTTP UI; it does not turn the SDK into its separate headless mode.

The actual Swift path is `AnyEmbeddedRuntime.swift` → `PinkhaAnyEmbeddedBridge.startBound` → `Lib.MobileStartBoundWithResult`. It passes managed mode and a per-start control token, with a loopback HTTP listener requested as 127.0.0.1:0. That loopback HTTP port is not the LAN discovery or synchronization port. No secret value was read or logged in this review.

## Release configuration and declarations

App c821 Info.plist declares exactly these NSBonjourServices:

- `_anytype._tcp`
- `_pulse._tcp`

It does not declare `_any._tcp`. The Pulse declaration relates to the existing logger/debug route; it does not connect Any's discovery driver to Heart.

Release-MiniAppsOwner currently sets `PINKHA_DISABLE_LOCAL_PEER_DISCOVERY=YES`. Info.plist forwards the setting. GlobalServicesConfiguration installs the no-op PinkhaDisabledLocalDiscovery under that flag, and AuthMiddleService sets the original AccountSelect.disableLocalNetworkSync input. This is a real gap in original Heart LAN functionality, not proof that local discovery works without an entitlement. That flag is not propagated through the Any embedded options above and is not evidence that Any's raw driver has been replaced.

Original paths:
`Anytype.xcodeproj/project.pbxproj`,
`Anytype/Supporting files/Info.plist`,
`Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift`,
`Anytype/Sources/Pinkha/Network/PinkhaDisabledLocalDiscovery.swift`,
`Modules/Services/Sources/Services/Auth/AuthMiddleService.swift`,
`Modules/ProtobufMessages/Sources/DiscoveryProxyAdapter.swift`,
`Modules/ProtobufMessages/Sources/PinkhaAnyEmbeddedBridge.swift`.

No separately identified Anytwo source route was found in the examined current product paths. A different engine or artifact must have its own exact source/ABI map before attributing ports or behavior to it.

## Apple interpretation and required acceptance

Apple TN3179 distinguishes declared, specific Bonjour service operations from direct IP multicast/broadcast and arbitrary service browsing. On iOS, direct multicast send/receive is an entitlement-relevant operation. Therefore the existing Heart DNS-SD seam alone cannot justify removing the current multicast gate while Any still selects its raw driver. Local-network permission behavior needs physical-device testing; Simulator behavior is not a substitute.

Official source: https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy

A future supported bridge must preserve real registration, browse, resolution, peer address/port delivery, removal, cancellation, account/session lifetime and foreground/background behavior for both original service types. It must use the SDK's existing SetDriverFactory seam and the host's existing DNSService implementation. If gomobile needs a new public symbol, a new source-bound native artifact is required before its Swift consumer can be integrated. Global P2P and the original authorization/data paths are separate and must remain intact.

Required runtime evidence includes actual iOS device discovery and synchronization between authorized peers, Local Network allow/deny and recovery, account/logout and foreground/background cleanup, IPv4/IPv6 behavior appropriate to the original contract, and absence of raw fallback on the bridged iOS route. No such acceptance is claimed by this source report.

## Evidence retained

`NATIVE49D-FULL-SOURCE-READBACK.json` is the complete original-manifest comparison receipt.
`ROUTE_BINDINGS.json` records selected exact route sources and the original binary/source joins.
The earlier public-source comparison and its four mismatches are retained; the mismatches were resolved from the exact native Git source, not dismissed. The initial path-mapping attempt and later-worktree 15-file differences remain separate raw observations.
