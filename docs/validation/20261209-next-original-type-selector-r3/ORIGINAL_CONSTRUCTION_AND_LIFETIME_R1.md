# Original selector construction and lifetime boundaries

## Actual original constructors

| Original caller | Existing construction | Authority passed into selector |
|---|---|---|
| ObjectTypesLibraryView | spaceId, settings .library, style .navbar, callback opening the original type editor using returned ObjectType.id/spaceId | Space/settings/callback only; no editor owner, source binding or account/document generation |
| EditorSetCoordinatorViewModel.setQuery | data.spaceId, settings .queryInSet, callback queryData.onSelect(type.id) then clear setQueryData | Space/settings/callback only; no editor owner, source binding or account/document generation |
| SetObjectCreationSettingsCoordinator.showTypesSearch | setDocument.spaceId, settings .setByRelationNewObject, original dismissTopPresented then onSelect(type) | Space/settings/callback only; no editor owner, source binding or account/document generation |
| TypeSearchForNewObjectCoordinatorViewModel.typeSearchModule | spaceId, settings .newObjectCreation, original shouldDismiss and object/chat/bookmark creation callback | Space/settings/callback only; no editor owner, source binding or account/document generation |

Only immutable original spaceId/settings and callback are constructed. New presentation/request/selection IDs are private UI bookkeeping, not account/document source generations, write authority or a substitute native owner. No new initializer parameter or caller change is proposed.

## Original service and invocation

WorkspaceService.installObject directly awaits ClientCommands.workspaceObjectAdd(request with exact objectID/spaceID).invoke, then decodes original ObjectDetails.

workspaceObjectAdd produces Invocation(messageName: WorkspaceObjectAdd) whose synchronous native body serializes request, calls Lib.ServiceWorkspaceObjectAdd and decodes response.

withUncancellableHandler.cancelAndFail cancels the inner task and immediately resumes the caller throwing CancellationError. Already-admitted native DispatchQueue work can continue. Therefore a cancelled caller or vanished sheet is not physical native completion.

Without consumer cancellation of that installation task, the original await completes only after the original native invocation has returned or rejected before dispatch; original response/event handling remains unchanged. No consumer replay/checker is used to claim this executed.

This is source reasoning for the inspected original concrete service path. It is not a runtime result, rollback guarantee, process-wide install lock, proof of absent native writes on error, or a claim that arbitrary alternate protocol implementations provide a physical-completion receipt.

## Why the generic editor operation API is not instantiated here

No concrete original selector caller constructs or supplies EditorDocumentWriteSourceBinding / EditorDocumentWriteOwner. A generic API declaration is not a qualified ownership construction.

When a legitimate source binding exists elsewhere, performOperation validates its original captures; creates EditorDocumentWriteOperation; binds InvocationDispatchContext; exact message-name preparation produces a permit; the native queue calls begin immediately before invokeTask; InvocationDispatchCompletion.finish runs after that native body returns. finishOuter plus runningRPCs determine onDrained, so outer cancellation alone cannot declare drain.

Leave those original producer contracts unchanged. Do not mint a binding from a UI Boolean, fresh local lifetime, Space string or fabricated document. Do not replace or erase any inherited original InvocationDispatchContext.

## Delivered consumer lifetime

- Keep the original selector initializer and all caller bodies byte-exact. Use the existing real WorkspaceServiceProtocol installation call and preserve inherited task-local context.

- Reserve one selection synchronously before spawning its retained unstructured task. Never cancel that admitted install task for search replacement, view disappearance, child presentation or normal retirement. Deinitialization does not cancel the task. The asynchronous closure retains required original service/request values without retaining a retired UI owner.

- Use a separate captured presentation/result/selection identity to decide whether a completion may publish a toast, error or callback. Retiring UI identity suppresses publication; it does not claim to cancel native work or free the pending same-instance installation early.

- Keep the same-instance busy record until the original retained operation returns; a reopened same model cannot start a competing selection while that old operation is pending. An old completion may clear only its matching operation. Do not claim cross-instance idempotency.

- Read search tasks remain cancellable and checked before each subsequent original service phase. They do not own or cancel installation.

- Installed-type selection remains synchronous and read-only: no participant edit, editor owner, source-binding or native mutation gate. Only current rendered result/presentation identity and duplicate-completion protection apply.

- Library install availability may use the existing original participant/Space observation, without claiming that UI observation is native admission authority. Do not invent or duplicate permission policy or SDK gates. The unchanged native service and any inherited legitimate original binding remain authoritative.

- Never automatically retry installation. A failure may follow a committed native mutation; preserve a visible error, refresh read results explicitly when useful, and require a new user action for another install. No rollback guarantee.

- Preserve original create-child callbacks and all existing creation/producers. Lifecycle bookkeeping must distinguish an actual child presentation from leaving the selector. No parent editor ownership is synthesized.

The actual implementation also binds each row to its rendered search request and compares original identities by raw UTF-8 where identity equality is required. Immutable settings continue to control pins, lists, bookmarks, files, chat, templates and not-for-creation inclusion. A participant-removal event clears the original editable UI observation; a callback from a retired observation cannot update a different appearance. View disappearance also clears that UI observation.

## Actual original create cover

The original View+Sheet.swift implementation of anytypeSheet(item:) uses fullScreenCover. The original creation producer dismisses its sheet and then invokes the supplied completion synchronously. These bodies remain unchanged.

The consumer creates an identity around the unchanged CreateObjectTypeData. A real child onAppear must match that identity before a completion is accepted. Parent onDisappear may be the full-screen child taking over, so it retires search reads without treating the not-yet-completed original create handoff as an editor navigation authority. A child onDisappear records disappearance, preserving the one synchronous original completion until the actual matching onDismiss. Actual onDismiss retires the matching child. A disappeared child cannot re-mount itself using an old callback.

This is exact source wiring to the original lifecycle mechanisms. No fabricated UIKit completion, timer-based dismissal, alternate creator, SDK binding or write owner is supplied.

## Verification boundary

These conclusions come from full original source inspection and complete source/tree publication comparison. The 49 App fixture methods are delivered source and remain NOT_RUN. Native account switching, SDK admission, UIKit event timing and visual Hebrew/RTL behavior require the original native acceptance lane.
