# Hosted conversation integration

Pinkha release source `eab6df3148568171ef102fe26721c4be332d83f1` used Hanlin
`58a3ade7353cc083263124730e246560eeb14daa` according to the release staging
receipt and nested Git checkout. The local package path must now contain
`183775d7b200a8c46d873dd6f55c6e4809cc7933` or the reviewed integrated
successor that also includes the independently owned MiniApps work. Verify
the staged Git revision and build receipt together. The local package path
does not enforce a revision.

## Ownership

| Boundary | Owner |
| --- | --- |
| Conversation, transcript, composer, picker, model persistence, streaming, inline interaction, reasoning, references, attachments, OpenUI and A2UI | HanlinConversationView and its original ChatView and HanlinAppAgentSessionOwner |
| Provider and model settings | HanlinApplicationPanelView in the shared application context. Pinkha provides the existing Settings destinations |
| Editor account, Space, scene, document revision, ordered selection, read consent, return navigation, native confirmations and receipts | Pinkha presentation host and Heart or Any access implementation |
| Combined tool routing and cancellation | SDK embedded router validates a combined catalog, then delegates to the original scoped authority |
| Execution persistence | SDK application store or the original injected SQLite lease. The latter owns canonical CAS writes. A SwiftData-only clear cannot clear an external store |
| Row reuse | SDK checks an optional scope digest. Existing unscoped rows remain unclaimed. Each mount requires a fresh live authority |

The simulator-only deterministic save fixture retains its own controlled
transport. Its old UI automation needs requalification against the new
original SDK controls. It cannot establish product acceptance.

## Acceptance still required

Run the SDK embedding tests and original Pinkha tests on the combined pin.
Verify lightweight migration from a populated store, scoped draft and
history reopening, provider setup from an empty catalog, cancellation,
repeated picker presentation, persistence after restart, and a real answer.
Check that account, scene, revision and selection changes revoke access.
Verify the original consent and separate write confirmation on both engines,
local and external read scopes, save receipts, active-only strip, inline tools
and rich message parity. Record side-by-side iPad evidence in Hebrew and
English. Verify Node startup independently with the crash owner.
