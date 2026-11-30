# Proposed English and Hebrew error catalog additions

## Scope

One resource-file change based on Anytype aa1d3d6352d8f9edfbdc062b3410bd29f3910968. Add exactly the 51 lookup keys introduced by the genuine generated Error+Localization.swift difference from 0587a58f017550096dfeabded3075d8328ed7d44 to 177ba2bd54c69a8b56043a2ab033386127c6f496. No generated Swift, error code, argument, locale-selection, fallback, runtime or workflow source is changed.

`Modules/ProtobufMessages/Sources/Loc/Resources/LocalizableError.xcstrings`

| Identity | Before | Proposed after |
|---|---|---|
| Git blob | d4f933aa9b31819a4859413b71868d66722e3c99 | 236ab8a1c1740ffc37583ea0c84d6d768c7626f1 |
| Whole bytes | 522,639 | 546,208 |
| Catalog entries | 106 | 157 |
| Localized values | 2,492 | 2,594 |

The exact baseline 586c98bcc17dee425664224e508fc0e8df277678 and current aa1d catalog bodies are identical. One insertion at UTF-8 byte 522,612 adds 23,569 bytes. Removing that entire inserted span restores all 522,639 original bytes. All original entries, languages, values, state fields, key order, whitespace and final newline remain intact. The additions follow the existing `extractionState: manual` and `stringUnit.state: translated` convention, with only `en` and `he` localizations.

## Wording decisions

The genuine generated protocol comments preserve observations after cancellation and copy refusal, and an append receipt can remain present after a durable write followed by an error. The strings therefore describe the request or available result without asserting that nothing was written, that changes were rolled back, or that retry is safe.

Five terms need explicit review: `copyRefused` reports that the full result is unavailable; `unresolved` and schema `conflict` stay at note settings because the enum names do not identify a more specific cause; `snapshotChanged` describes changed information used for the request rather than claiming edited content; `projectionBehind` avoids internal projection vocabulary; and `readLimit` states no numeric maximum. `Account.Select.notEnoughFreeSpace` mentions opening the account and does not invent a byte placeholder because the existing localization call takes no arguments.

English and Hebrew values contain no format specifiers, interpolation tokens, directional-control characters or hidden control characters. Existing formatted values and the generated `arguments: []` behavior remain untouched. The catalog's `translated` state is an existing schema convention, not evidence of runtime or native-speaker review.

## Exact proposed values

| Key | English | Hebrew |
|---|---|---|
| Anytype_PinkhaTorahAuthorizedOperationRead.badInput | This request is not valid. | הבקשה אינה תקינה. |
| Anytype_PinkhaTorahAuthorizedOperationRead.unsupportedVersion | This request is not supported. | הבקשה הזו אינה נתמכת. |
| Anytype_PinkhaTorahAuthorizedOperationRead.permissionDenied | You do not have permission to perform this action. | אין לך הרשאה לבצע את הפעולה הזו. |
| Anytype_PinkhaTorahAuthorizedOperationRead.notLoggedIn | Sign in to continue. | יש להתחבר לחשבון כדי להמשיך. |
| Anytype_PinkhaTorahAuthorizedOperationRead.accountChanged | The active account changed. | החשבון הפעיל השתנה. |
| Anytype_PinkhaTorahAuthorizedOperationRead.targetStateUnavailable | This content is currently unavailable. | התוכן הזה אינו זמין כרגע. |
| Anytype_PinkhaTorahAuthorizedOperationRead.historyUnavailable | The information needed for this action is unavailable. | המידע הדרוש לפעולה הזו אינו זמין. |
| Anytype_PinkhaTorahAuthorizedOperationRead.snapshotChanged | The information used for this request changed. | המידע שעליו מבוססת הבקשה השתנה. |
| Anytype_PinkhaTorahAuthorizedOperationRead.projectionBehind | Up-to-date information is currently unavailable. | מידע מעודכן אינו זמין כרגע. |
| Anytype_PinkhaTorahAuthorizedOperationRead.readLimit | Too much information was requested at once. | התבקשה כמות גדולה מדי של מידע בבת אחת. |
| Anytype_PinkhaTorahAuthorizedOperationRead.cancelled | The request was canceled. | הבקשה בוטלה. |
| Anytype_PinkhaTorahAuthorizedOperationRead.deadlineExceeded | The request exceeded its time limit. | תם הזמן שהוקצב לבקשה. |
| Account.Select.notEnoughFreeSpace | There is not enough free space to open this account. | אין מספיק מקום פנוי כדי לפתוח את החשבון הזה. |
| Annotation.Import.Cancel.badInput | The cancellation request is not valid. | בקשת הביטול אינה תקינה. |
| Annotation.Import.Cancel.runtimeUnavailable | Import cancellation is currently unavailable. | ביטול הייבוא אינו זמין כרגע. |
| Annotation.Import.badInput | The import request is not valid. | בקשת הייבוא אינה תקינה. |
| Annotation.Import.runtimeUnavailable | Import is currently unavailable. | הייבוא אינו זמין כרגע. |
| Annotation.Import.canceled | The import request was canceled. | בקשת הייבוא בוטלה. |
| Annotation.Import.permissionDenied | You do not have permission to import these notes. | אין לך הרשאה לייבא את ההערות האלה. |
| Annotation.Import.attemptConflict | This import request conflicts with another import request. | בקשת הייבוא הזו מתנגשת עם בקשת ייבוא אחרת. |
| Annotation.Import.copyRefused | The full import result is unavailable. | תוצאת הייבוא המלאה אינה זמינה. |
| Annotation.Schema.Register.badInput | The note setup request is not valid. | הבקשה להגדרת ההערות אינה תקינה. |
| Annotation.Schema.Register.unresolved | Could not confirm the note settings. | לא ניתן לאמת את הגדרות ההערות. |
| Annotation.Schema.Register.conflict | Conflicting note settings were found. | נמצאה סתירה בהגדרות ההערות. |
| Annotation.Schema.Register.canceled | The note setup request was canceled. | הבקשה להגדרת ההערות בוטלה. |
| Annotation.Schema.Register.runtimeUnavailable | Note setup is currently unavailable. | הגדרת ההערות אינה זמינה כרגע. |
| Annotation.Schema.Register.permissionDenied | You do not have permission to set up notes in this space. | אין לך הרשאה להגדיר הערות במרחב הזה. |
| Pinkha.TorahOperations.Append.badInput | This request is not valid. | הבקשה אינה תקינה. |
| Pinkha.TorahOperations.Append.unsupportedVersion | This request is not supported. | הבקשה הזו אינה נתמכת. |
| Pinkha.TorahOperations.Append.permissionDenied | You do not have permission to perform this action. | אין לך הרשאה לבצע את הפעולה הזו. |
| Pinkha.TorahOperations.Append.notLoggedIn | Sign in to continue. | יש להתחבר לחשבון כדי להמשיך. |
| Pinkha.TorahOperations.Append.accountChanged | The active account changed. | החשבון הפעיל השתנה. |
| Pinkha.TorahOperations.Append.targetUnavailable | This content is currently unavailable. | התוכן הזה אינו זמין כרגע. |
| Pinkha.TorahOperations.Append.historyUnavailable | The information needed for this action is unavailable. | המידע הדרוש לפעולה הזו אינו זמין. |
| Pinkha.TorahOperations.Append.projectionBehind | Up-to-date information is currently unavailable. | מידע מעודכן אינו זמין כרגע. |
| Pinkha.TorahOperations.Append.readLimit | Too much information was requested at once. | התבקשה כמות גדולה מדי של מידע בבת אחת. |
| Pinkha.TorahOperations.Append.cancelled | The request was canceled. | הבקשה בוטלה. |
| Pinkha.TorahOperations.Append.deadlineExceeded | The request exceeded its time limit. | תם הזמן שהוקצב לבקשה. |
| Pinkha.TorahOperations.Append.collision | Conflicting changes were found. | נמצאו שינויים סותרים. |
| Pinkha.TorahOperations.ReadTarget.badInput | This request is not valid. | הבקשה אינה תקינה. |
| Pinkha.TorahOperations.ReadTarget.unsupportedVersion | This request is not supported. | הבקשה הזו אינה נתמכת. |
| Pinkha.TorahOperations.ReadTarget.permissionDenied | You do not have permission to perform this action. | אין לך הרשאה לבצע את הפעולה הזו. |
| Pinkha.TorahOperations.ReadTarget.notLoggedIn | Sign in to continue. | יש להתחבר לחשבון כדי להמשיך. |
| Pinkha.TorahOperations.ReadTarget.accountChanged | The active account changed. | החשבון הפעיל השתנה. |
| Pinkha.TorahOperations.ReadTarget.targetUnavailable | This content is currently unavailable. | התוכן הזה אינו זמין כרגע. |
| Pinkha.TorahOperations.ReadTarget.historyUnavailable | The information needed for this action is unavailable. | המידע הדרוש לפעולה הזו אינו זמין. |
| Pinkha.TorahOperations.ReadTarget.projectionBehind | Up-to-date information is currently unavailable. | מידע מעודכן אינו זמין כרגע. |
| Pinkha.TorahOperations.ReadTarget.readLimit | Too much information was requested at once. | התבקשה כמות גדולה מדי של מידע בבת אחת. |
| Pinkha.TorahOperations.ReadTarget.cancelled | The request was canceled. | הבקשה בוטלה. |
| Pinkha.TorahOperations.ReadTarget.deadlineExceeded | The request exceeded its time limit. | תם הזמן שהוקצב לבקשה. |
| Pinkha.TorahOperations.ReadTarget.collision | Conflicting changes were found. | נמצאו שינויים סותרים. |

## Retention and acceptance boundary

The active 152-row source-retention map 9235b02aa7b77b49b4a7f8942b23f5931a050370 contains no row for this resource. A separate inactive one-row proposal pins the authentic baseline and proposed replacement. The active map is unchanged. Its prior generated-source row's statement that the 51 keys were absent is retained as the original adoption observation.

Whole JSON parsing, exact key/locale validation, complete forward/reverse byte reconstruction and primary Git readback are qualified. Compiler, App, UI, visual, runtime language selection and translation acceptance are NOT_RUN. This file proposes source text for Root review; no final ref or build is changed.
