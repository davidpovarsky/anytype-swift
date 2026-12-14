# Native readback ACK after the development merge

Source: `88b73927541ff939a1f451858ddc5cd2acc5cb53`, the published
`codex/chatgpt-wave15-v5-shira-development-02-20261214` graph.

The four focused original/new cases passed on Mac1 from 18:01:23 to
18:01:49 UTC on 14 December 2026 (26.227 seconds, exit 0, no timeout).
This is a new execution after integration of both ACK95925691 and Yael's
footnote indexing change. It does not reuse the earlier candidate result.

## Graph and scope

All 854 committed files in the five local Swift package modules were verified
against this exact commit before and after execution. The new
`PinkhaFootnotes.swift` SHA256 is
`37cc5671f8f59f34a0ce3ff47bb260691b73647229e8d705aa42487cbc560f94`;
`PinkhaSemanticTextAnchor.swift` is
`91a0af5617c075d029dea9266606f04da2aa3e7623bafe12225e2cb208c84899`.
The accepted adapter remains `d1bb77aa91e6d79522cf8a85188211fea4bca463ce0c2936a6bc18b53e6fe612`.
All three original dependency revisions and the package lock were unchanged.

The two public-apply version-token regressions and the original field-patch
preservation and uncertain-write no-replay cases each passed once. The full
command, individual XCTest events, graph manifest and raw log are retained
in `postmerge88b739/`. No test, provider or product code changed for this run.

## Physical return and retained product

A separate observation at 18:03:49 UTC confirmed PID/group 74900 absent,
no owned build/test process, all 854 source files unchanged and three clean
pinned checkouts. Future owned RAM/new disk are 0/0. The original test bundle
is retained at
`/Users/m1/builds/pinkha-noam-v5-d1ead333-ud-56df3cb9/ack-postmerge-products/UnifiedDocumentsSDKTests.xctest`.
Its executable is 44,583,296 bytes, SHA256
`f056d7bf24b9f4472c6ad63be9f17af5ee7afa08a56e8f3f6ba7a254dfe740d1`.
The full bundle manifest is in the independent closure receipt.

The source packet and raw evidence also remain at
`/mnt/development/projects/agent-evidence/shira-v5-noam-56df3cb9/ack-readback/`.
This qualification covers SDK fixture behavior and the merged package graph.
It does not establish native storage, transport, UI or three-consumer durable
ACK acceptance. The previously observed Drive quota failure is unchanged;
no remote archive success is claimed.
