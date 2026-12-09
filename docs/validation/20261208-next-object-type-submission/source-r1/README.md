# Original Object Types: preserve the draft until creation succeeds

Task: 1221279849119184. Owner: agent-8af61d3d52e94198b2d2a0e250635bbb / chat-f4487ab8e6b34c8dabbdda5d676e76ed.

## Problem and behavior

The original information form dismissed synchronously before the native create request completed. The create view model launched an unretained throwing task. A service error therefore closed the visible draft, and repeated submissions could issue duplicate creates.

The original four files now keep creation in the existing form. A pending submission uses the original button progress/disabled behavior. The original TypesService call receives the exact submitted names, icon, color and space ID. A failure retains the full draft, displays the original failure toast, and permits an explicit user retry. Successful creation dismisses and completes once. A per-request UUID, retained cancellable task and weak owner across the native await reject late results after disappearance or owner release. There is no automatic retry of an ambiguous native result.

The existing ObjectTypeInfo view/view model gains a defaulted dismissal option and progress input. Only the create form opts out of immediate dismissal; the original synchronous edit callback and preview behavior keep their defaults. Native services, RPCs, SDKs, analytics methods, layout, names/plural handling, icon selection, and existing callers remain original.

## Exact source scope

- Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeViewModel.swift
- Anytype/Sources/PresentationLayer/Modules/CreateObjectType/CreateObjectTypeView.swift
- Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoViewModel.swift
- Anytype/Sources/PresentationLayer/ObjectTypeSearch/NewTypeCreation/ObjectTypeInfoView.swift
- New AnytypeTests/ObjectTypeCreationSubmissionTests.swift

The shared source is 83eac610282470663ef9ae493070ee4576f07d49. The isolated baseline adds only the new fixture; the candidate changes exactly these four original source files and its own validation documentation. The identical fixture uses only original baseline APIs.

## Original acceptance fixture

Fifteen component methods exercise the real original view models through the existing TypesServiceProtocol boundary: exact request arguments; current success; duplicate pending submission; post-success and callback reentry; full draft retention; explicit edited retry; service cancellation/retry; owner release before first task entry and during the native await; late success/failure; replacement and independent form lifetimes; and original synchronous edit, name/plural and icon behavior.

A fixture-local task-local lifetime token observes completion of the original unstructured task without adding production hooks or changing its API. Its separate completion flag uses NSLock. Every wait has a five-second deadline; cleanup retires all controlled continuations, releases the owners, waits for original task lifetimes and restores the original Factory registration/cache stack. The original TypesService implementation is not replaced in the product. Only the test's existing protocol boundary controls response order and errors.

The project already includes AnytypeTests as its original synchronized root, with TEST_HOST pointing to Anytype.app/Anytype. No project, host, service or target is added. These are component fixtures, not mounted-sheet, live RPC, network or device acceptance.

## Evidence and authority

The complete source inverse contains four whole-file forward/reverse chains with 18 indexed edits, five byte-identical original functions, 19 protected original input bodies, and the identical 15-method fixture. The source review also pins the original editor caller, service protocol/implementation, Factory registration and push/pop mechanism, public model constructors and original StandardButton/Toast contracts.

Root explicitly allocated these exact original UI paths after fresh Asana/Git/Heartbeat and the existing bounded three-host ownership audit. This is the narrow current user-authorized original UI exception; no global ownership register is changed. All 2,495 observed child groups and both transports were closed. All 72 observed source bodies matched the fixed shared source; no exact dirty path or fixture was observed. Unknown registrations and bounded discovery limits remain unknown.

The full private ownership proof is retained on GCP:
object-type-create-submission-preclaim-r1/complete-original-object-type-five-path-ownership-r1.json
1,822,891 bytes, SHA256 22f9404841aae56c0c36bb242acc4e5dde7bb81d81d140b5c7e0f583918a5062.
Only this reference and scoped results are public. Raw other-project ownership or lease bodies are not included.

## Current validation boundary

Source implementation and whole-byte reconstruction are complete. Swift compilation, all 15 original App-hosted methods, mounted-sheet dismissal/error presentation, real RPC, iPad/iPhone and TestFlight are NOT_RUN for this increment. The original App owners must allocate the existing target and its resource window. Source role remains 160 MiB disk / 256 MiB RAM; Native/App allocation is zero. Parent/full-App/shared integration gates remain open.
