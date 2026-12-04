# Revision restore target and outcome presentation

## Scope

Task [1221187166613096](https://app.asana.com/0/1219604672449660/1221187166613096), IDEA07. Source base `f1dd886063636608c6928251d5da453c0c8d962a`. Owner: the actual research_inspector worker of PINKHA-COMPLETION-PRO-02, conversation `conv-cce8f3d8842c413da6bb0f3840d8b95c`.

The existing History View allows its Close button and swipe dismissal while an original restore call is pending: its guard only considers the naming form. The generic operation helper also suppresses CancellationError without a restore-specific outcome. Dismissal is permitted by this source; this does **not** mean dismissal itself cancels its unstructured Task. The existing confirmation retains the correct original RestorePlan, but displays neither the target revision ID nor its name/date.

Fresh allocation readback: all129 project tasks and all nine IDEA requirements were read through complete pagination;21:49 UTC,89 actual GCP worktrees plus one bare mirror had no dirty/index/untracked overlap or read errors in the reserved paths. Shared Git/GitHub source was f1dd. Root allocated this consumer scope. The isolated worktree was created clean21:53:51 UTC. Original native producer/checkpoint/SDK/Journal/T5 authority remains with its original owners.

## Original acknowledgement and authority

The complete original controller `PinkhaNativeRevisionController.swift` remains SHA256 `dddb6599238cdbceae5a58b4912198006c828462a73d4bf55383b03ea4fbc764`. The complete bookmark store `PinkhaRevisionBookmarks.swift` remains SHA256 `ca5f074520f81f34451961732262b353cc34244378c547fb86e2f356a11f5471`.

The unchanged `prepareRestore` supplies the real immutable RestorePlan, including original snapshots. The unchanged `restoreConfirmed(plan,recoveryName)` is an explicit per-operation async throwing call inside the original owner's mutation envelope. It validates the durable current revision, preserves the original recovery bookmark, calls the original setVersion, checks the original content readback, merges bookmark names and refreshes history. A normal return acknowledges that whole operation. An error or cancellation may occur after setVersion, including during readback, merge or refresh; a throw cannot generally establish rollback or that no content changed.

This leaf changes no controller/store body, checkpoint/recovery creation, snapshot, original owner validation, CAS, native history command or SDK. It neither manufactures a native owner nor substitutes a history producer.

## Consumer behavior

The genuinely used transient `PinkhaRevisionRestorePresentation` tracks exact UTF8 target/current IDs, preparatory generation, explicit confirmation and one active request. The View keeps and passes the ORIGINAL prepared plan rather than reconstructing one from those presentation IDs.

The confirmation identifies the target by its existing name or actual native date, plus the exact ID. A retired preparatory read cannot present a late confirmation. Restore admission latches synchronously before Task creation. Close/swipe and opening a second preview are fenced only while restoration is active; ordinary preparatory reads may still be dismissed and are retired without retiring a write.

Only the existing controller's normal per-call return marks an acknowledged outcome; there is no post-return cancellation check. Failure before entering the original call is distinct from an entered original operation that did not return confirmation. The latter retains an explicit potentially changed-content outcome, the target identity and any matching original recovery-revision preview. It does not automatically retry. A new attempt requires the original preparation and a fresh confirmation.

The existing naming, comparison and generic read helpers are preserved. Inverting the nine exact View edits reconstructs the entire base View SHA256 `7ab7a8678d86b1f11d7acd65dd58f59467af2544a048b5a4f3fac849ddf2a8c5`.

### Source-level confirmation ordering hardening

Reviewed earlier cutoff `dc21d7ea53c275c827bd875abc2eecca28703420` remains preserved. Its View-only successor separates dialog visibility from the retained original plan. An automatic SwiftUI dismissal updates only the visible Boolean; it cannot retire the selected Button action's input. Explicit Cancel and parent disappearance still retire preparation. A new explicit Restore first retires a hidden old confirmation and obtains a fresh original plan. The active operation is admitted once against the exact original plan.

Core619a, all six e8f7 test methods, the native controller and the bookmark store are unchanged. This is source-level ordering hardening, not a reproduced mounted defect. SwiftUI confirmation action/dismissal order and real presentation remain explicit mounted acceptance obligations; the Core tests do not prove that behavior.

## Exact source inputs

| File | SHA256 |
| --- | --- |
| `Anytype/Sources/Pinkha/Authoring/RevisionBookmarks/PinkhaRevisionHistoryView.swift` | `3dbe7e922ad9e0e91c019b1897cb058a70b006baf4e1207e3d7d35aaec51186f` |
| `Modules/PinkhaKit/Sources/PinkhaKit/Authoring/RevisionBookmarks/PinkhaRevisionRestorePresentation.swift` | `619a6e6cbf9fdf6d20fd365c1f273c59d0567423a79a70f71da45fad2ddcf5bc` |
| `Modules/PinkhaKit/Tests/PinkhaKitTests/Authoring/PinkhaRevisionRestorePresentationTests.swift` | `e8f786c9796aa9385bf3cf04d6314a70e3167e690a184919e7a3f0188af4ed00` |

## Qualification status

**NOT_RUN**: the six new original-package methods and exact changed App grammar. No compiler/native job has been launched for this leaf. The separately frozen basket-cost598211 baseline retains its original NOT_RUN_RESOURCE process-list timeout and is not changed by this feature.

The six focused methods cover exact byte-distinct IDs, stale preparatory completion, active duplicate/dismissal fencing, held post-call error/cancellation, a normal acknowledgement despite a cancelled consumer Task, and pre-call failure plus stale result retirement. Controlled continuations exercise timing of the actual presentation state only. They are not native owners, history services or evidence of a real restore.

Whole-App typecheck, mounted confirmation/VoiceOver/keyboard, original native restore/Undo, persistence, concurrent clients and release acceptance remain separate OPEN/NOT_RUN gates. No prior accepted methods are selected for replay. Original native source and private evidence are preserved.
