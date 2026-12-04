# Native revision naming: retain the exact draft until acknowledgement

Asana child: `1221200402528606` (IDEA07).
Declared base: `bbca20055221e175339f1e7d2b6abe98ae5fa90b`.

## Existing consumer gap

The original history View presents naming in a dismissing alert. It calls the original async throwing `nameCurrentEdition(_:)` or `nameEdition(_:name:)`; a later error is displayed on the parent. Opening naming again sets the text to an empty string. This source-level flow loses the entered name after an expected non-durable-current refusal or a failed save/list acknowledgement. No mounted reproduction or native checkpoint result is claimed here. The existing synchronous busy admission was already present and is not described as defective.

## Behavior

A native naming form retains the exact user text and the explicit current-or-native-revision target through failure. An existing draft cannot be replaced silently. Synchronous admission captures an immutable request before its Task; duplicate saves, editing and dismissal are refused only while that naming submission is active. The original controller still selects/validates the actual current durable revision or reads the exact existing native revision. The consumer dismisses only when that per-call original operation returns normally, without consulting the parent/global error.

The store still owns trimming and persistence. The form checks the same nonempty trimmed, 120-character name limit, while retaining the user's raw UTF8 input and exact native target bytes. A throw can occur after a native save if its following list/readback fails: the draft is retained with an explicit uncertainty message, no success is inferred and no automatic retry is sent. A normal returned acknowledgement is not reversed by a cancellation check afterward. Explicit Cancel discards only a settled draft.

The original history preview, revision pickers, comparison and restore flows remain in place. The current edition remains unavailable until the original producer exposes a matching durable revision; this change does not manufacture a checkpoint, version ID or document copy.

## Preservation and scope

Exactly three Swift paths: existing `PinkhaRevisionHistoryView.swift`, new `PinkhaRevisionNamingPresentation.swift`, and five new `PinkhaRevisionNamingPresentationTests` methods. The pure state is the actual View's state, not a substitute native owner or history service. An inverse of the declared View edits reconstructs the complete base file.

The complete original controller remains SHA256 `dddb6599238cdbceae5a58b4912198006c828462a73d4bf55383b03ea4fbc764`; original bookmark store/comparison remains `ca5f074520f81f34451961732262b353cc34244378c547fb86e2f356a11f5471`. No checkpoint, save/CAS, metadata schema, native ownership, SDK, producer, provider or restore method changes.

## Qualification cutoff

**Source implementation only: the five new native methods and one exact App grammar parse are NOT_RUN.**

Prepared tests cover exact-byte targets/current intent; retained user text and blocked duplicate/edit/dismiss during a controlled asynchronous failure; a returned acknowledgement after task cancellation; unchanged name validation/raw input; and superseded completion/manual-attempt isolation. Controlled results exercise completion timing only and are not real native history, storage, permissions or owner observations. Earlier accepted suites will not be replayed.

Full App typecheck, mounted naming/keyboard/VoiceOver, actual native save/list/permission/owner retirement, iPhone/iPad and release acceptance remain separate. The original IDEA07/T5/SDK/Go/Journal owners retain their scopes.
