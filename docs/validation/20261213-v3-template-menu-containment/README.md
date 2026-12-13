# Original template editor settings menu containment

## Product correction

Base: `153fcbb2a14245324580f768e23dad255dd2fe05`, preserving the two Set
creation fixes above App `3be47afe643dfcc997013db4bd225c1f2226cbd0`.

The original `TemplateEditingViewController.setupView` constructs the original
`ObjectSettingsMenuContainer` in a local `UIHostingController`, but retains only
its `UIView`. `setupLayout` inserts that view into the original navigation area
without establishing a parent/child view-controller relationship. The embedded
editor already has a retained controller and proper containment. The settings
menu is responsible for the original cover, icon, Properties, history and
publishing sheets, so its hosting controller needs the same container lifecycle.

This correction retains the existing hosting controller, calls `addChild` before
inserting its view with the unchanged constraints, and calls `didMove(toParent:)`
after insertion. It leaves the menu, its output, sheet routes, navigation, editor,
selection button, typography, colours and layout unchanged. The output stays
weak. If it has already disappeared when the screen loads, the existing
no-menu branch remains intact. There is no new container, renderer or menu.

Apple documents the relationship and callback sequence in
[addChild(_:)](https://developer.apple.com/documentation/uikit/uiviewcontroller/addchild(_:))
and [didMove(toParent:)](https://developer.apple.com/documentation/uikit/uiviewcontroller/didmove(toparent:)).
This is a source-confirmed containment gap, not a claim that a particular sheet
failure or presentation regression was observed on a running device.

## Original source and ownership

Product path:
`Anytype/Sources/PresentationLayer/ObjectCreationSettings/Views/Editing/TemplateEditingViewController.swift`.
Its entire 4,006-byte preimage is identical at the current base and official
Anytype `7f4faf14b1d14274564a182c223d408527ce028f`, SHA256
`22613437a5a93a16b28feb45c428817e7846004ac2cf1cc7f606a092717b5653`.
A literal inverse of the scoped changes restores every preimage byte.

The explicit V3 owner authorization and Shira's original document/navigation
assignment cover this correction. A wrapper cannot restore containment for the
private locally-created hosting controller without replacing the original
screen. The narrow upstream exception is appended to the existing register;
the complete 286,175-byte prefix at the base is preserved.

Original UI map: Asana `1221014094580415`, template/editor areas.
Isolated source branch:
`codex/chatgpt-wave15-v3-ayala-template-menu-20261213`.
Worktree:
`/mnt/development/projects/pinkha-v3-ayala-template-menu-49d39a71`.
The live App checkout and Noga's Hanlin settings/activity files are not edited.

## Focused tests and remaining execution

`TemplateEditingMenuContainmentTests` adds two real App component test methods.
They construct the actual original template controller, its actual original
menu hosting controller and a plain embedded editor. The first verifies both
controllers' UIKit parent relationship and view hierarchy, then repeats the
original load request to rule out duplicate children. The second verifies that
a released weak output still leaves the original editor without an empty menu
child. Construction must not invoke an output action. The original controlled
Space provider isolates the menu model's initial Space lookup.

These tests do not create a window, trigger a menu action, open a native document,
or replace the original menu implementation. They establish a component gate,
not mounted sheet, lifecycle-after-dismissal or visual parity acceptance.
No Swift compiler is present on the source host: both methods are **NOT_RUN**.
Noga's focused peer review has been requested; it is not a native test result.

Source checks cover the exact inverse, product/test hashes, original preimage
comparison, unchanged existing tests/fixtures/SDK/controller inputs and existing
synchronized test-target membership. The machine-readable selectors omit
parentheses and can be passed to the original `AnytypeTests` target after the
candidate has a qualified App build.

Actual four-configuration UI execution remains assigned to Ayala. The prior
UI-only build and receipts remain intact. There is no new compiler, mounted UI,
physical-device or TestFlight acceptance from this source change.

Rollback is a normal isolated commit revert. No persistence or data migration is
introduced.
