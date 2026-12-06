# Original download lifecycle — qualified source component

The original download flow now rejects HTTP error bodies before handing bytes to the preview or document picker, ignores completion/progress callbacks after cancellation, closes once, and releases its own native session at every terminal outcome.

Native source: `e38187c24eca331e07af85fe77c9d1f7d0f38ba8`. Parent qualified root: `5baee4c49c534328285437ecd2700d3e6943a053`. This handoff preserves later root source through normal integration. Claim:1221198706377035; agent:agent-3f0aa566e5f5467cb3a39b8f30884658; conversation:conv-255b921ab603498188a57fe1ea49dfdb.

## Actual result

| Frozen cohort | Actual outcome | Time UTC |
| --- | --- | --- |
| R1 controller, original f05 fixture |0 tests; stopped before dependency/source/native work because the previously managed download cache was absent |08:37:59 |
| R2 unchanged original behavior, corrected fixture2a1 |12 methods,4 passed and8 failed;23 assertions; no fixture-drain failure |08:45:19 |
| R3 original producte381, identical fixture |20 methods passed;0 failures,0 skips,0 runtime warnings |08:51:41 |

R3 executes the same twelve lifecycle methods and all eight earlier byte-preservation methods together. The source comparison proves that only the two allocated original product files differ from R2; all86 measured inputs, five source/test symlinks, three remote revisions and658 dependency sources are retained and bound to the actual results.

The historical8 gate measured75 inputs. The new inventory includes all tracked original package inputs, the new test and current original root Handler/Loc deliveries; the component recipe is unchanged in a new isolated directory. The precise differences are in historical-input-accounting.json. This is not a rollback to the older root.

## Product behavior

Both original response paths use the same narrow HTTP status guard. All2xx, native redirects and nonHTTP behavior remain. The existing moveDownloadedFile implementation, filename/Unicode handling, collision-safe directories and failure preservation are byte-identical.

The original view model retains its actual session. Every delegate callback must match that session/task and the active state. State is retired before cancellation, invalidation, close or handoff, so a real callback already received by Foundation cannot publish after Cancel. Repeated Cancel/Done do not issue another close. Success/failure/cancel invalidate only the owned per-instance session; URLSession.shared remains untouched.

The sole baseline seam is a per-instance SessionFactory whose default expression is exactly the original Foundation construction. The tested component symlinks the original three App files and two genuine test files, consumes full original AnytypeCore/Loc/Logger/AppTarget plus original locked dependencies, and uses real UIKit, URLSession, NWListener and NWConnection. There is no copied model, fake session, replacement SDK or alternate download implementation.

## Fixture corrections and actual fences

Independent review found the first fixture waited for listener cancellation without proving every accepted connection had ended. That fixture was not executed: R1 stopped before native work. The corrected helper is frozen in both actual R2 and R3; all twelve test method bodies and assertions remain unchanged.

Network events from the owned serial native queue are forwarded FIFO to main. Cleanup observes the actual listener and every accepted connection cancelled state and every registered send/receive completion. It also observes original native session completion/invalidation and forwarding-delegate retirement. Those results jointly control cleanup; a timeout fails and retains inputs. There is no quiet-period success rule. A deterministic Cancel is inserted after an actual Foundation callback arrives and before unchanged original forwarding in the same stack/temp-file lifetime; this is explicitly a native interleaving, not a recorded UI tap.

## Immutable custody

- R2:138470704 bytes, SHA256 `99a38b2e3e2e45ca492be96f9ec8fa67ca4cffc4a94b784290747c554f1afd1d`,2719 verified members.
- R3:27471852 bytes, SHA256 `3e510bec5a62b1d19ba5049283bbf65745a0108204a03d6b2cb86f004e631272`,1196 verified members.

Both packets use manifest.json, include the full executed binary, xcresult, logs, exact original source/dependencies, available module products, Loc resources and actual process/lease closure. All members and symbolic-link targets were checked. Original fractional mtimes are preserved in the index; tar mtimes use their integer seconds, exactly as recorded by the builder.

The package cache was obtained from the installed original mac-storage planner using current dependency/toolchain inputs. Existing private derived/source caches were retained. No foreign cache, source, process or resource limit was changed.

## Remaining acceptance

This is a qualified original-source component result. Full original App presentation, UIDocumentPicker interaction, physical iPhone/iPad and TestFlight remain open. Both original uncompiled callers are preserved and hashed, but this result does not claim they were executed as a full App. No native replay is requested for this documentation handoff.
