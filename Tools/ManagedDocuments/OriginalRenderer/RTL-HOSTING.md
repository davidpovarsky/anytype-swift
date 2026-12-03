# Hosting the original editor in a Hebrew interface

The prepared original editor inherits the host application's interface direction. The host establishes that direction on the real containing navigation view before the editor is attached to its window. For a Hebrew interface, the existing UIKit presentation contract is:

```swift
let navigation = UINavigationController(rootViewController: mount.viewController)
navigation.view.semanticContentAttribute = .forceRightToLeft
window.rootViewController = navigation
window.makeKeyAndVisible()
```

This is presentation context for the original renderer. It does not modify document text, stored alignment, native style, a source anchor, or account/session ownership. Hosts using another interface direction should supply that actual direction. A Hebrew document's content alone does not select the host application's interface language.

## Original direction policy

`TextBlockViewModel.textBlockContentConfiguration` creates the existing `PinkhaTextDirectionUIKitAdapter` context. The original `TextBlockContentView` applies that context after its normal styler and refreshes it when the row attaches to its window. These calls remain active in the prepared editor target.

For automatic paragraph alignment, `PinkhaWritingDirectionPolicy` derives the visual default from the inherited interface direction. Existing explicit formatting remains governed by the original policy. `PinkhaTextDirectionUIKitAdapter.applyDisplayAlignment` writes an explicit typing base direction for an empty row. A populated paragraph retains UIKit's natural bidirectional text resolution. Consequently, the `UITextInput.baseWritingDirection` getter may return `.natural` for correctly rendered populated Hebrew text; that getter alone does not establish actual RTL layout.

The initial managed adapter still preserves explicit forced native writing directions as opaque, read-only content until their exact source-to-renderer mapping is qualified. This hosting contract does not widen its admitted document formats or alter that guard.

## Focused acceptance boundary

The retained R4 input used an inert host with no RTL container context and expected an explicit right-to-left base-direction getter for populated Hebrew text. Its native journey completed real UIKit insertion, a signed native mutation acknowledgement, current read, same-document child-editor close/reopen and owner drain, but the direction assertion failed. That failure remains in the immutable R4 evidence packet.

The source successor establishes the actual host's RTL context and observes inherited UIKit direction, the original effective alignment, and real caret geometry across the complete first Hebrew grapheme cluster. It requires the leading caret to be on the RTL side of the actual input bounds and the next Hebrew caret to advance left. It records those values before input and after the original editor reopens, alongside original saved/reopened screenshots. The populated base-direction getter is retained as observed data. The fixture never sets direction on the text view or its text storage.

This is one focused original UIKit/native paragraph gate. The eleven previously qualified projection methods are reused on unchanged implementation inputs. The successor's geometry assertions require an actual Simulator run; source review does not establish their success, structural keyboard support, physical-device support, or three installed application acceptance.
