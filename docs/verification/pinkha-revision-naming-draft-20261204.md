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

At source commit `17336b96ec7763070e708404febae46de7ff8252`, the implementation was published before execution. The five new methods and one exact App grammar parse were initially **NOT_RUN**; the exact-source qualification below records their subsequent execution.

Prepared tests cover exact-byte targets/current intent; retained user text and blocked duplicate/edit/dismiss during a controlled asynchronous failure; a returned acknowledgement after task cancellation; unchanged name validation/raw input; and superseded completion/manual-attempt isolation. Controlled results exercise completion timing only and are not real native history, storage, permissions or owner observations. Earlier accepted suites will not be replayed.

Full App typecheck, mounted naming/keyboard/VoiceOver, actual native save/list/permission/owner retirement, iPhone/iPad and release acceptance remain separate. The original IDEA07/T5/SDK/Go/Journal owners retain their scopes.

## Exact-source native qualification — 4 December 2026

The original full PinkhaKit package at source `17336b96ec7763070e708404febae46de7ff8252` ran exactly the five new `PinkhaRevisionNamingPresentationTests` methods with Apple Swift 6.4.2 on Mac2, `--jobs 1`. They passed with **5 tests, 0 failures**. The original clean TorahInspectorCore dependency remained `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`; the Package manifest and original production controller/store were not replaced.

Native execution ran from 21:18:57.228670 to 21:19:45.962097 UTC. All **230 recorded package/dependency/App input hashes** were unchanged before and after the run. The exact History View subsequently passed `swiftc -frontend -parse`, finishing at 21:19:46.396899 UTC. That is grammar acceptance only. Earlier accepted methods were not selected.

The fresh admission and the runner's start/native/grammar gates recorded `ps -axo pid=,comm=` and checked the full names `swift-frontend`, `swiftc`, `xcodebuild`, `swift-build`, and `swift-test`. Each execution gate had no matching compiler row. The admission recorded 50% free memory, approximately 62.1 GB free disk, the active own storage pin, and the clean exact source/dependency. This is evidence for the observed admission points, not continuous host-wide absence.

| Binding | SHA256 |
| --- | --- |
| History View | `7ab7a8678d86b1f11d7acd65dd58f59467af2544a048b5a4f3fac849ddf2a8c5` |
| Naming presentation | `14a608bd7e81e5377958ae16bd58f9a49d1b2a27f7b512c76b11049f16aedf15` |
| Five new tests | `00d1729d2695c108db22fa48da27115f6c944282cac64b8c07f676f1cfc13f72` |
| Native receipt | `e5956b59b417d013bfb1ad7e16e5d73571c0ea8a95b0c484d05f5aa21934d314` |
| Native log | `2a206445bfa96cd3f90fbc57240cf796f9d72dc1f0045160c1bcf3f7e5506ac9` |
| Input manifest | `1c6d124a4b50a664ad95c7502e5d07582009b57eb77ee6f19758baab52feda4a` |
| Exact App grammar receipt | `13dffdbcaf30be279a34faaf7b01e927103dfdffdba629e3128162c3a63c1bb5` |
| Closed evidence packet | `05b56b8d7f2eb1dee0b46ce930a7d5b6c7a63d5a7c3cedf9bb59f022a7e684cd` |
| Evidence manifest | `1cbb963025f3c4c42a7dd81e8ee0bdefc68a8c22aa49077c1d495d791aecd498` |
| Dual-host verification receipt | `ed7b38ca91f2343ffcddeab2e83bdefe52626ed64df01fd9bb609209659b6a77` |

The private closed packet contains 132,588 bytes, 15 regular members and 14 indexed payloads, including raw process gates, exact runner, source staging, logs and receipts. Every payload hash was independently verified on Mac2 and again on the development server at 21:25:13.273333 UTC. Both verified copies remain retained; no archive upload is claimed. Precise private evidence locations are recorded in the Asana handoff.

Independent source review of these exact three files found no blocking consumer issue and verified the original controller/store plus the unchanged comparison/restore suffix. The executed pure state is genuinely used by the View. The controlled completion tests establish its draft/request behavior; they do not establish native history writes or mounted sheet behavior. Whole-App typecheck, focus/keyboard/VoiceOver, original permissions and owner retirement, actual checkpoint/save/list/readback, iPhone/iPad and release acceptance remain open.
