# MASTER current-source review and Hebrew activity proposal

Source: `a0f052d0c744b40276c248799e61bd9c057b1ac1`, tree `a7da35cf2409bbdd8f40dffdb64ca0ac5deff0aa`. Root reports the later `e8d6a83e` checkpoint adds evidence/control files only. The exact source joins in this review remain anchored to a0.

**The 18 missing Hebrew entries remain a concrete source gap.** A separate one-file patch is prepared. The direction/list findings describe existing explicit policy; the property/quote screenshot causes remain unproved by source alone.

## Current findings

| MASTER item | Current source result | Next action |
|---|---|---|
| UI-07: Hebrew activity strings | Workspace is 598/616 HE. All 18 missing entries are `Chat.Activity.*`. UI is 741/741 HE. | Review and adopt only the attached HE18 catalog patch. |
| UI-02: English content aligned right in Hebrew UI | Shared policy deliberately separates content base direction from UI-language automatic alignment; both engines and original test expectations use it. | Coordinate an explicit shared W2 policy change if that is the desired behavior. Preserve explicit formatting and no automatic data writes. |
| UI-01: property name/value positions | Four named components are exact at a0, 8f2 and d565. UIKit retains name width 40%, spacing 12 and leading value host; separate SwiftUI wrapper remains centered. | Compare equal fixture/viewport/engine and actual host frames before altering original components. |
| UI-03: quote line | Heart still constructs its original 2pt accent line. LayoutProxy `.left/.right` names map to leading/trailing anchors. Ordinary AnyNative uses an intentional quote glyph. | Correct the physical-anchor allegation; inspect frame/clipping/color/reuse on a real matched product. No screenshot engine attribution. |
| UI-04: list markers | Numeric marker layout consults UI direction, not content. Existing attach/layout refresh remains. | Any content-driven placement change must include block marker/text layout and coordinate with paragraph policy; changing digit alignment alone is insufficient. |
| UI-05: English “Tag” | UI catalog already contains `תגית` and `%lld תגיות`. Property names flow from stored metadata. | Bind the canonical property key/sourceObject and rename state; never translate arbitrary user names or tag values. |
| UI-06: heights/counts/corner marker | No matched current runtime comparison is available in this source-only audit. | Preserve the original fixture comparison as pending. |

## Minimal source anchors

- Shared policy: [PinkhaWritingDirectionPolicy.swift](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/PinkhaKit/Sources/PinkhaKit/RTL/PinkhaWritingDirectionPolicy.swift#L57) and its [original content-direction expectation](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/PinkhaKit/Tests/PinkhaKitTests/RTL/PinkhaWritingDirectionPolicyTests.swift#L23); [AnyNative delegation](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeWritingPolicy.swift#L20).
- Quote: [original line implementation](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Text/Base/Views/TextBlockIconVIew.swift#L177) and [directional pin implementation](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/LayoutKit/Sources/LayoutKit/ConstraintLayout/LayoutProxy.swift#L55). Native glyph: [AnyNativeBlockMarkerPolicy.swift](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/PinkhaAnyUI/Sources/PinkhaAnyUI/AnyNativeBlockMarkerPolicy.swift#L10).
- Properties: [original property stack](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/PresentationLayer/TextEditor/BlocksViews/Blocks/Property/PropertyBlockView.swift#L93) and [separate SwiftUI wrapper](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/PresentationLayer/Common/SwiftUI/Properties/PropertyViewProvider/PropertyNameValueView.swift#L24). Stored-name chain: [PropertyDetails](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/Services/Sources/Models/Properties/Models/PropertyDetails.swift#L50) → [tagProperty](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/Models/Properties/SinglePropertyBuilder.swift#L343) → [PropertyItemModel.name](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/PresentationLayer/Common/SwiftUI/Properties/PropertyViewProvider/PropertyItemModel.swift#L86).
- Tag translation: [existing Hebrew Tag values](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Modules/Loc/Sources/Loc/Resources/UI.xcstrings#L101574).
- Numbered markers: [original UI-direction adapter](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/Pinkha/RTL/PinkhaTextBlockLeadingMarkerAdapter.swift#L16).

## Proposed Hebrew additions

All keys below have prefix `Chat.Activity.`. Every original catalog entry has no `comment` field; no comments are inserted into the catalog. The original call-site comments and exact English objects are retained in `he18-proposal.json`.

| Key suffix | Exact English (one / other when plural) | Proposed Hebrew (one / other when plural) | Placeholders per form |
|---|---|---|---|
| `Activities` | %d activity / %d activities | פעילויות: %d / פעילויות: %d | `%d` / `%d` |
| `Announcement.Completed` | %@ finished | הפעילות של %@ הסתיימה | `%@` |
| `Announcement.Failed` | %@: a tool call failed | %@: הפעלת כלי נכשלה | `%@` |
| `CopyAsJson` | Copy as JSON | העתקה כ־JSON | none |
| `DefaultText` | Typing | בהקלדה | none |
| `Failed` | %d failed / %d failed | נכשלו: %d / נכשלו: %d | `%d` / `%d` |
| `Running` | %d running / %d running | בביצוע: %d / בביצוע: %d | `%d` / `%d` |
| `Settings.ShowTyping` | Show others when I'm typing | להציג לאחרים כשאני בהקלדה | none |
| `ShowDetails` | Show details | הצגת פרטים | none |
| `Status.Completed` | Completed | הושלמה | none |
| `Status.Failed` | Failed | נכשלה | none |
| `Status.NoRecentUpdates` | No recent updates | אין עדכונים אחרונים | none |
| `Status.Running` | Running | בביצוע | none |
| `ToolCall` | Tool call | הפעלת כלי | none |
| `ToolCalls` | %d tool call / %d tool calls | הפעלות כלים: %d / הפעלות כלים: %d | `%d` / `%d` |
| `Typing.One` | %@ is typing | %@ בהקלדה | `%@` |
| `Typing.Others` | %d other / %d others | %d נוסף / %d נוספים | `%d` / `%d` |
| `Typing.Several` | %@ and %@ are typing | %@ וגם %@ בהקלדה | `%@`, `%@` |

Count-label wording preserves `%d` in both plural forms without a forced singular numeric phrase. Typing uses gender-neutral `בהקלדה`; `וגם` composes with either a second name or a count of additional people. The completed announcement reports that the activity ended; it makes no saving/retry promise. `JSON`, agent text, JSON keys and argument order stay unchanged.

The original [call-site contract](https://github.com/davidpovarsky/anytype-swift/blob/a0f052d0c744b40276c248799e61bd9c057b1ac1/Anytype/Sources/PresentationLayer/Modules/Chat/Activity/ChatActivityText.swift#L34) explicitly excludes agent text and JSON keys from localization. It composes names/counts and voices the announcements only on the original completed/failed transitions.

## Exact preservation

- Catalog before: `8e8054aa2ff6e0e034b09c213a0623e877ea2038`, 2199016 bytes, SHA256 `131b268c26bc4b1244e1dff111542c2e84a6c9ea7b0301db746e89e2697a1ce4`.
- Catalog after: `88765ebbd7b5f66cbfa3746235c5d7922c73fb36`, 2203334 bytes, SHA256 `3e7aa6c585b1269268a40acd77cfbe1ed58975e2ec0b77fa89e0fcb7753c6f96`.
- Eighteen insertion operations add 4,318 bytes. The full UTF-8 forward/inverse passes; deleting only the new HE fields restores the original parsed document. All pre-existing bytes, 616 keys and 13,670 locale objects remain intact.
- Hebrew presence becomes 616/616; 23 translated leaves preserve all 15 format-placeholder occurrences and five original one/other plural structures. Generated Strings.swift remains `59734004d96d3f55be78513515413aaa108bb608`.
- W2 RootView donor `8785a01f` retains all 34 exact `AnyUIErrorText.text` calls (33 unique) in current `d44d4f97`, including six errors and account/Space/recovery/static labels. This is call-subset preservation, not whole-file equality.

No build, host observation, product artifact read, runtime test, existing-suite replay, Asana write or ref mutation was performed. Compiled localization/VoiceOver/bidi rendering remains untested. This patch is prepared for Root review and has not been integrated.
