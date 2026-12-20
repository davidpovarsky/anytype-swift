# iTorahBoardKit v1

Use the same checkout for Modules/iTorahBoardKit and Modules/UnifiedBoardDocuments. The latter borrows ManagedDocumentsAdapter from UnifiedDocumentsSDK 0.1.6, based on anytype-swift b849ee4f42dac6a8c0ff6202f88f8ed46d8bb599. Resolve relative paths before invoking SwiftPM. Set ITORAH_BOARD_PACKAGE to the absolute iTorahBoardKit folder in participating opt-in hosts. Notebook also accepts ITORAH_UNIFIED_BOARD_PACKAGE. An unconfigured consumer does not enable product access.

## Wire contract

BoardDocument.id is the stable logical UUID. Scope checks use accountID and workspaceID and the authenticated workspace reference. A board ID never grants access. JSON schemaVersion 1 uses normalized coordinates relative to a 1600 × 1000 page, top-left origin, radians, pressure in [0,1], SHA-256 lowercase hexadecimal asset references, and ordered elements. Links, anchor data and provenance belong to content. Viewports, cursors and transient selection stay local or in ephemeral presence.

The browser consumes Web/board.ts. Fixtures/board.json and Fixtures/asset.json are synthetic, shared between the two adapters. Test the same sources on each platform before updating pins. Version 1 permits JSON-compatible unknown fields and opaque base64 data. Use opaque strings for binary or arbitrary-precision content. Do not migrate a newer schema by decoding and writing it as v1. Reject an unsupported schema, retain the original data and require an explicit migrator before mutation.

| Content | Apple | Web | Limits |
|---|---|---|---|
| Rectangles, ellipses, diamonds, text | PaperKit | Excalidraw | Font metrics differ. Check Hebrew, links and rotation when editing. |
| Lines and arrows | PaperKit | Excalidraw | Advanced binding semantics need separate acceptance. |
| Ink | PencilKit | Free draw | Keep native payload. Portable projection does not prove brush parity. |
| Images | ImageMarkup | Board assets | Verify hash and permissions. Room upload limit is 256 KiB per image. |
| Unknown kind | Retain, read-only | Retain, read-only | No silent deletion or full-board flattening. |
| Engine-specific fields | apple extension | excalidraw extension | Rebuild stale projections from common data. Preserve other engine data. |

## Lifecycle and authorization

Open an already-enrolled document with BoardDocumentSession.read. Authorize every operation using the original host. Enroll only after explicit consent. Save immutable JSON revisions as managed assets with native version checks, stable operation IDs and a readback. A missing ACK requires reconciliation before retry. Hosts must keep the enrollment, account lifetime, original offline queue and asset grants under their existing owner. Never turn a historical revision into a live reference silently.

The Meetings private staging broker uses its existing room authority, SQLite transaction, upload limits and room retention policy. Only the host shares a blank room board. The presenter can also edit. Journal readers must revalidate membership and follow revision order. Clients can replay disjoint edits. Conflicting edits require user resolution. Room expiry remains authoritative for room-only content. Opening an existing personal Unified Document in a room requires a verified account-to-room grant and a shared durable revision authority. Do not copy private boards into the staging room or promote staging writes to the account store.

## Verification

On scaleway-mac run swift test in this directory. The optional BOARD_LOOPBACK_TEST=1 swift build --product BoardLiveTest builds the isolated macOS test client. Use only the synthetic fixture described in Meetings/tests/board/README.md and an SSH loopback tunnel. No test credentials belong in source or saved logs. The helper edits a PaperKit subelement through the same broker and validates the acknowledged revision. It does not exercise the entire iPad application.

Official Web dependency @excalidraw/excalidraw 0.18.1 (MIT) is pinned in Maktabah/Meetings/pnpm-lock.yaml. Apple uses system PaperKit and PencilKit on version 27. No Excalidraw editor is embedded on Apple. No third-party board server or additional CRDT is required.

Before release, verify physical Pencil, real authenticated account/room continuation, full product targets, accessible keyboard and split interaction, durable offline recovery, per-user undo, live presenter controls and end-to-end assistant edits. No production rollout is implied by the component checks.
