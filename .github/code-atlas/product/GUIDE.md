# Pinkha · יישום Anytype

[חזרה למפת המאגר](../../../CODE_ATLAS.md) · [תיקיות מימוש](MODULES.md) · [עץ מלא](TREE.md) · [מפתח נתיבים](paths.md) · [הצהרות נבחרות](symbols.tsv)

**davidpovarsky/anytype-swift** · [עץ הגרסה](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/) · 36,898 נתיבים

`codex/chatgpt-wave15-next-yael-integration-20261212` · `f014ef609e2811e9db118ca1dbec88809ee91556`

מקור ההשוואה — [anyproto/anytype-swift](https://github.com/anyproto/anytype-swift/tree/7f4faf14b1d14274564a182c223d408527ce028f) · 7f4faf14b1d14274564a182c223d408527ce028f

## משימה לדוגמה · שינוי עריכה של בלוק מסמך

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| יצירת תוכן | [`Anytype/Sources/Pinkha/Authoring`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Authoring) | [`Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift) [PinkhaAuthoringCoordinator](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift#L16) | ללא התאמה במקור |
| התאמת העורך | [`Anytype/Sources/Pinkha/Editor`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor) | [`Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorStrings.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorStrings.swift) [PinkhaSemanticAnchorStrings](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorStrings.swift#L7) | ללא התאמה במקור |
| מעבר בין בלוקים | [`Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/EditableBlocks.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/EditableBlocks.swift) | ↩ [UnifiedEditableBlocks](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/EditableBlocks.swift#L3) | ללא התאמה במקור |
| קלט עריכה | [`Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/TextEditInput.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/TextEditInput.swift) | ↩ [UnifiedTextEditInput](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/TextEditInput.swift#L4) | ללא התאמה במקור |
| בדיקות החוזה | [`Modules/UnifiedDocumentsSDK/Tests`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Tests) | [`Modules/UnifiedDocumentsSDK/Tests/UnifiedDocumentsSDKTests/TextEditInputTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Tests/UnifiedDocumentsSDKTests/TextEditInputTests.swift) [TextEditInputTests](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Tests/UnifiedDocumentsSDKTests/TextEditInputTests.swift#L5) | ללא התאמה במקור |

לפני שינוי משותף בדקו אם הוא תלוי ב־Anytype. הפרידו הרחבת מארח מחוזה המסמך. שמרו את האיות המדויק של AnytypeTests לעומת AnyTypeTests.

## איפה משלבים שינוי

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| יכולות משותפות | [`Modules/PinkhaKit`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaKit) | [`Modules/PinkhaKit/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaKit/Package.swift)  | ללא התאמה במקור |
| שילוב במארח | [`Modules/PinkhaAnyHost`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost) | [`Modules/PinkhaAnyHost/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost/Package.swift) [fixtureOption](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost/Package.swift#L22) | ללא התאמה במקור |
| עוזר | [`Modules/PinkhaAnyHanlin`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHanlin) | [`Modules/PinkhaAnyHanlin/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHanlin/Package.swift)  | ללא התאמה במקור |
| תוכן תורני | [`Anytype/Sources/Pinkha/Torah`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Torah) | [`Anytype/Sources/Pinkha/Torah/UI/TorahSourcesSearchView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Torah/UI/TorahSourcesSearchView.swift) [TorahSourcesSearchView](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Torah/UI/TorahSourcesSearchView.swift#L6) | ללא התאמה במקור |
| כיווניות | [`Anytype/Sources/Pinkha/RTL`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL) | [`Anytype/Sources/Pinkha/RTL/PinkhaDocumentIdentityStorage.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL/PinkhaDocumentIdentityStorage.swift) [PinkhaDocumentIdentityStorage](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL/PinkhaDocumentIdentityStorage.swift#L9) | ללא התאמה במקור |
| העברת נתונים | [`Anytype/Sources/Pinkha/Migration`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Migration) | [`Anytype/Sources/Pinkha/Migration/PinkhaImportedDocumentsView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Migration/PinkhaImportedDocumentsView.swift) [PinkhaImportedDocumentsView](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Migration/PinkhaImportedDocumentsView.swift#L9) | ללא התאמה במקור |

הטבלה מתארת סדר בדיקה מומלץ. הדוגמאות בתיקיות הן נקודות עיון. התאימו את השינוי למחלקה או לממשק הקיימים לאחר בדיקת הקריאות והבעלות.

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים. קראו את הוראות המאגר והוראות התיקיות החלות על הקובץ. [`AGENTS.md`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AGENTS.md)
2. השוו את שורות היעד למקור ולהיסטוריה. שמרו את קוד המקור ואת החוזים הקיימים. הרחבה מקומית שייכת לשכבת הפורק. נתיב חדש או שונה אינו הוכחת בעלות.
3. ודאו שהקובץ נכלל ביעד, בחבילה או ברישום הנכון. [`Anytype.xcodeproj/project.pbxproj`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype.xcodeproj/project.pbxproj) · [`Modules/Loc/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/Loc/Package.swift) · [`Modules/Logger/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/Logger/Package.swift) · [`Modules/Services/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/Services/Package.swift) · [`Modules/AppTarget/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/AppTarget/Package.swift) · [`Modules/DeepLinks/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/DeepLinks/Package.swift) · [`Modules/DesignKit/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/DesignKit/Package.swift)
4. התחילו בבדיקה הקרובה לפעולה, שחזרו את המקרה המקורי והוסיפו מקרה גבול. [`Modules/UnifiedDocumentsSDK/Tests`](https://github.com/davidpovarsky/anytype-swift/tree/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Tests) · [`AnytypeTests/PreviewMediaCachePathTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AnytypeTests/PreviewMediaCachePathTests.swift) · [`AnytypeTests/LibrarySearchNavigationTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AnytypeTests/LibrarySearchNavigationTests.swift) · [`AnytypeTests/ObjectTypeSearchLifetimeTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AnytypeTests/ObjectTypeSearchLifetimeTests.swift) · [`AnytypeTests/PinkhaMiniAppsEditPlannerTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AnytypeTests/PinkhaMiniAppsEditPlannerTests.swift)
5. ודאו שההפרש כולל רק את השינוי שלכם. תעדו גרסה, קבצים ובדיקות בפועל.

```sh
git status --short --branch
git rev-parse HEAD
git log -5 --oneline -- "Anytype/Sources/Pinkha/Authoring"
git diff --check
```

## עץ ברמה העליונה

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .githooks/  (2)
  .github/  (102)
  AGENTS.md
  AnyTypeTests/  (91)
  Anytype/  (2443)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (195)
  AnytypeWidget/  (49)
  Config/  (5)
  Dependencies/  (2)
  Distribution/  (1)
  MiniApps/  (6)
  Modules/  (4364)
  NativeApp/  (12)
  PinkhaStage1Acceptance/  (15)
  Scripts/  (13)
  Tools/  (8066)
  docs/  (21195)
  fastlane/  (17)
  source-carriers/  (136)
```

## אינדקס לפי שמות ונתיבים

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| בנייה וכלים | 6123 | [`Modules/PinkhaKit/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaKit/Package.swift) · [`Modules/PinkhaAnyHost/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost/Package.swift) |
| בדיקות | 1420 | [`Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeHostTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost/Tests/PinkhaAnyHostTests/NativeHostTests.swift) · [`Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaSpaceManifestTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaKit/Tests/PinkhaKitTests/PinkhaSpaceManifestTests.swift) |
| מימוש נוסף | 1127 | [`Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorStrings.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorStrings.swift) · [`Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/TextEditInput.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/UnifiedDocumentsSDK/Sources/UnifiedDocumentsSDK/TextEditInput.swift) |
| מודלים וחוזים | 498 | [`Anytype/Sources/Pinkha/Torah/UI/PinkhaTorahPropertiesModel.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Torah/UI/PinkhaTorahPropertiesModel.swift) · [`Anytype/Sources/Models/ImageSide.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Models/ImageSide.swift) |
| רכיבי ממשק | 124 | [`AnytypeWidget/AnytypeWidget.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/AnytypeWidget/AnytypeWidget.swift) · [`Anytype/Sources/Pinkha/AI/PinkhaHanlinLaunchButton.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/AI/PinkhaHanlinLaunchButton.swift) |
| מסכים ותצוגה | 787 | [`Anytype/Sources/Pinkha/Migration/PinkhaImportedDocumentsView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Migration/PinkhaImportedDocumentsView.swift) · [`Anytype/Sources/Pinkha/Torah/UI/TorahSourcesSearchView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Torah/UI/TorahSourcesSearchView.swift) |
| שירותים וגישור | 205 | [`Anytype/Sources/Pinkha/RTL/PinkhaNavigationGestureBridge.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL/PinkhaNavigationGestureBridge.swift) · [`Anytype/Sources/Pinkha/Editor/AnytypeHeartSemanticAnchorService.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor/AnytypeHeartSemanticAnchorService.swift) |
| מצב ובקרים | 405 | [`Anytype/Sources/Pinkha/Migration/PinkhaMigrationSelectionStore.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Migration/PinkhaMigrationSelectionStore.swift) · [`Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyEditorDocumentStore.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Modules/PinkhaAnyHost/Sources/PinkhaAnyHost/AnyEditorDocumentStore.swift) |
| ניווט ופעולות | 71 | [`Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorSelectionCoordinator.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Editor/PinkhaSemanticAnchorSelectionCoordinator.swift) · [`Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/Authoring/Native/PinkhaAuthoringCoordinator.swift) |
| אחסון ונתונים | 89 | [`Anytype/Sources/Pinkha/RTL/PinkhaDocumentIdentityStorage.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL/PinkhaDocumentIdentityStorage.swift) · [`Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionPersistence.swift`](https://github.com/davidpovarsky/anytype-swift/blob/f014ef609e2811e9db118ca1dbec88809ee91556/Anytype/Sources/Pinkha/RTL/PinkhaTextDirectionPersistence.swift) |

העץ משקף את גרסת המקור שלפני הוספת המדריך. הסיווג האוטומטי הוא כלי איתור. סימוני ההצהרות נלקחו מסריקה טקסטואלית של קובצי מפתח לפי מזהה Git. היקף הבדיקות במדריך הוא המלצה בלבד.
