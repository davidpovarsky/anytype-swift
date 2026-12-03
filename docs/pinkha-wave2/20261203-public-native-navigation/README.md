# FINAL02 public native navigation continuation

## Source and scope

This separate commit follows the UI04 source commit `2d9dd1a45bdfe9b21cbf5209e75331a978153c11`. It changes the original `FullScreenSwipeNavigationController.swift` and its existing component test file. The original Home, SwiftUI navigation path/coordinator and application acceptance files are unchanged.

The old full-screen pan invoked UIKit's private `handleNavigationTransition:` selector. The current user instruction requires public Apple APIs. The replacement observes the public system edge recognizer and, on iOS26+, UIKit's public `interactiveContentPopGestureRecognizer`. Apple documents that native content recognizer as handling leading-to-trailing pans across the content area. API availability and behavior were checked in Apple's primary documentation on 2026-12-03: https://developer.apple.com/documentation/uikit/uinavigationcontroller/interactivecontentpopgesturerecognizer.md.

The observer neither replaces delegates nor enables/disables recognizers. Reconfiguration removes only this controller's observer before adding it once. Existing progress and cancellation callbacks remain; the event observer safely checks whether the public recognizer provides pan translation. UIKit remains responsible for arbitration, navigation stack eligibility and the interactive transition. Earlier systems retain the public system edge recognizer; pre26 full-content parity is not asserted.

## Meaningful checks and unchanged acceptance

`PinkhaNavigationGestureBridgeTests` retains its three component selector names. Tests verify actual native recognizer/delegate identity through opposite app directions, repeated observer setup, and real hidden-bar UINavigationController push/pop lifecycle. The obsolete synthetic custom-pan predicate test is replaced because the app no longer implements UIKit eligibility. The existing normalized-progress assertions remain unchanged.

The original `PinkhaStage1AcceptanceUITests.testAppWideDirectionPersistenceAndInteractiveBack` remains byte-for-byte unchanged. It already exercises full-content and edge swipes, short cancellation and completed pop, mismatched app/device language, every original document kind, exact entered text and cold reopen. Root owns that actual app gate; this source packet does not claim it passed. In particular, hidden-navigation-bar behavior and native recognizer pan/progress callbacks need real runtime observation.

## Evidence status

- Authenticated original blobs: verified against exact dfed and protected586 baseline.
- Forward/reverse source patch roundtrip: PASS, original bytes restored exactly.
- Swift compilation: NOT_RUN in this source-only environment.
- UIKit component execution and real app acceptance: NOT_RUN, shared native owner.
- Physical iPad/iPhone, light/dark, multitasking, VoiceOver and Dynamic Type acceptance: not established by this change.

`source-change-manifest.json` binds the source blobs and SHA256. `retention-map-operations.json` is a narrow integration proposal, not a replacement map: it covers the prior UI04 changes plus this navigation source and preserves concurrent Properties metadata. `upstream-register-append.md` is an append-only proposed exception record for root's composed integration. Current map/register files are intentionally not overwritten in this branch.

