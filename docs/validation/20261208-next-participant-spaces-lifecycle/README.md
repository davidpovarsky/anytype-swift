# ParticipantSpaces consumer lifecycle

The original `ParticipantSpacesStorage` kept its own published list after `stopSubscription()` and could overwrite the retained detached task when `startSubscription()` was called again. Cancelling the most recent task could then leave an earlier consumer active. The separate space and participant providers do not clear this consumer's independent `AtomicPublishedStorage` value.

This change keeps the same component, protocol, original `combineLatest`, models, permission mapping and four default factories. The existing consumer becomes an actor that owns one retained task and a generation. An admitted start clears the consumer snapshot and installs one task; an already cancelled start or repeated start leaves the existing consumer alone. Stop retires the generation, clears the published value, cancels the retained task, and waits for that downstream task. Its continuation does not clear a replacement that entered while it was waiting. Late updates and completion from retired generations cannot modify the current consumer. Deinit cancels a waiting consumer.

The synchronous published accessors remain available through the original locked `AtomicPublishedStorage`. The space-sharing calculation and all protocol extension publishers are preserved byte for byte. A narrow initializer accepts the same four original protocols for genuine App fixtures; the default initializer still obtains the same factories in the original order.

## Source and fixture scope

- Existing product: `Anytype/Sources/ServiceLayer/ParticipantSpaceStorage/ParticipantSpacesStorage.swift`.
- New fixture: `AnytypeTests/Services/ParticipantSpacesStorageLifecycleTests.swift`.
- Base: accepted ProfileStorage lineage `1c9bc4b3d3e64b0c39a9957e4b9e4a618e8fa4db`, inheriting shared `83eac610282470663ef9ae493070ee4576f07d49`.
- Owned Asana child: `1221303302810006`.

The fifteen fixtures use real `SpaceView`, `Participant`, Combine and async-sequence interfaces. They preserve original mapping/permission behavior and exercise stop, restart, cancellation, duplicate starts and a retained old upstream continuation. Positive/drain and negative observation windows are finite at two seconds. They measure no performance property. Every fixture is **NOT_RUN**: no Swift typecheck, App target build, mounted interaction or Native execution was performed in this source phase. The added initializer is a candidate source seam; no baseline fixture execution is claimed.

## Boundaries

Original Login startup draining and provider start/stop order remain unchanged. This consumer change neither replaces nor joins the providers or AsyncAlgorithms' entire internal upstream task hierarchy. It joins its own retained downstream task. Provider snapshot freshness, account authority, RPC and SDK behavior remain with their original owners; this is not an atomic cross-provider or cross-account authorization snapshot. No mounted UI incident or permission bypass is asserted.

The exact three-host ownership read observed eighteen original consumer copies and no dirty exact path. Four broken-Git materialized foreign copies and all bounded unknown roots remain held and were excluded from writes. Only this new isolated branch changes the owned consumer and fixture. Full private ownership payloads remain private. The source-only reservation is 64 MiB disk / 256 MiB RAM, included once; this product has no Native allocation.
