# Pinkha · יישום Anytype

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`codex/chatgpt-wave15-native-hanlin-catalog-acceptance-20261216`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `codex/chatgpt-wave15-native-hanlin-catalog-acceptance-20261216` · **בסיס מסונכרן:** `9400e8fae4ee` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `17,400` · **תיקיות קוד:** `2,330`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (codex/chatgpt-wave15-native-hanlin-catalog-acceptance-20261216)

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .editorconfig
  .gitattributes
  .githooks/  (2)
  .github/  (103)
  .gitignore
  .mcp.json
  .pre-commit-config.yaml
  .ruby-version
  AGENTS.md
  AnyTypeTests/  (91)
  Anytype/  (2444)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (201)
  AnytypeWidget/  (49)
  CLAUDE.md
  CODE_ATLAS.md
  Config/  (5)
  Dependencies/  (2)
  Distribution/  (1)
  EVIDENCE_ARCHIVE.md
  GEMINI.md
  Gemfile
  Gemfile.lock
  LICENSE.md
  Libraryfile
  Makefile
  MiniApps/  (6)
  Modules/  (4412)
  NativeApp/  (12)
  PROJECT_BOARD.md
  PinkhaStage1Acceptance/  (15)
  README.md
  Scripts/  (15)
  TASTE_INVARIANTS.md
  Tools/  (7987)
  crowdin.yml
  docs/  (1715)
  fastlane/  (17)
  source-carriers/  (136)
```

### התפלגות נתיבים (codex/chatgpt-wave15-native-hanlin-catalog-acceptance-20261216)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| שירותים וליבה | 5404 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| משאבים ונכסים | 3512 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 2638 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 2386 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| בדיקות | 1295 | `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` · `AnyTypeTests/Chat/DiscussionMessageCountObserverTests.swift` |
| מודלים וחוזים | 1053 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| תיעוד | 770 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בנייה וכלים | 342 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

[תיקיות מימוש](.github/code-atlas/MODULES.md) · [עץ מלא](.github/code-atlas/TREE.txt) · [מפתח נתיבים](.github/code-atlas/paths.md) · [הצהרות נבחרות](.github/code-atlas/symbols.tsv)

**בחירת גרסה** · המדריך להלן מתייחס לענף ברירת המחדל `develop`. לפני עריכה השוו את ענף העבודה ואת מזהה הגרסה. המפה מתעדת את מבנה הפרויקט ואינה מעניקה הרשאות כתיבה.

מדריכים נוספים למבנים אחרים באותו מאגר

- [`codex/chatgpt-wave15-next-yael-integration-20261212` · f014ef609e](.github/code-atlas/product/GUIDE.md)
- [`pinkha/testflight-r107-20261211` · ab88794629](.github/code-atlas/registry/GUIDE.md)

**davidpovarsky/anytype-swift** · [עץ הגרסה](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/) · 5,791 נתיבים

`develop` · `ca2f4e8470ece8335e49b0f648155e7953faf08c`

מקור ההשוואה — [anyproto/anytype-swift](https://github.com/anyproto/anytype-swift/tree/7f4faf14b1d14274564a182c223d408527ce028f) · 7f4faf14b1d14274564a182c223d408527ce028f

## משימה לדוגמה · מעקב אחר הצגת אובייקט

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| מודלים | [`Anytype/Sources/Models`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Models) | [`Anytype/Sources/Models/ImageSide.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Models/ImageSide.swift)  | זהה למקור |
| שכבת ליבה | [`Anytype/Sources/CoreLayer`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/CoreLayer) | [`Anytype/Sources/CoreLayer/Navigation/UIKitModule.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/CoreLayer/Navigation/UIKitModule.swift)  | זהה למקור |
| מסכים | [`Anytype/Sources/PresentationLayer/Modules`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/PresentationLayer/Modules) | [`Anytype/Sources/PresentationLayer/Modules/Chat/ChatView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/PresentationLayer/Modules/Chat/ChatView.swift)  | נתיב משותף שהשתנה |
| רכיבים משותפים | [`Anytype/Sources/PresentationLayer/Common`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/PresentationLayer/Common) | [`Anytype/Sources/PresentationLayer/Common/LOCALIZATION_GUIDE.md`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/PresentationLayer/Common/LOCALIZATION_GUIDE.md)  | זהה למקור |

לשינוי של Pinkha NEXT עברו למדריך ענף העבודה. אין להעתיק התאמות לתוך השכבות המקוריות של Anytype.

## איפה משלבים שינוי

| תפקיד | מקום בעץ | דוגמה או הצהרה | השוואת הדוגמה |
|---|---|---|---|
| שכבת יישום | [`Anytype/Sources/ApplicationLayer`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/ApplicationLayer) | [`Anytype/Sources/ApplicationLayer/AppScene.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/ApplicationLayer/AppScene.swift)  | זהה למקור |
| שירותים | [`Modules/Services`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Services) | [`Modules/Services/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Services/Package.swift)  | זהה למקור |
| ווידג׳ט | [`AnytypeWidget`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeWidget) | [`AnytypeWidget/AnytypeWidget.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeWidget/AnytypeWidget.swift)  | זהה למקור |
| בדיקות | [`AnytypeTests`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeTests) | [`AnytypeTests/Markdown/InlineMarkdownListenerTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeTests/Markdown/InlineMarkdownListenerTests.swift)  | זהה למקור |

הטבלה מתארת סדר בדיקה מומלץ. הדוגמאות בתיקיות הן נקודות עיון. התאימו את השינוי למחלקה או לממשק הקיימים לאחר בדיקת הקריאות והבעלות.

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים. קראו את הוראות המאגר והוראות התיקיות החלות על הקובץ. [`AGENTS.md`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AGENTS.md)
2. השוו את שורות היעד למקור ולהיסטוריה. שמרו את קוד המקור ואת החוזים הקיימים. הרחבה מקומית שייכת לשכבת הפורק. נתיב חדש או שונה אינו הוכחת בעלות.
3. ודאו שהקובץ נכלל ביעד, בחבילה או ברישום הנכון. [`Anytype.xcodeproj/project.pbxproj`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype.xcodeproj/project.pbxproj) · [`Modules/Loc/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Loc/Package.swift) · [`Modules/Logger/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Logger/Package.swift) · [`Modules/Services/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Services/Package.swift) · [`Modules/AppTarget/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/AppTarget/Package.swift) · [`Modules/DeepLinks/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/DeepLinks/Package.swift) · [`Modules/DesignKit/Package.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/DesignKit/Package.swift)
4. התחילו בבדיקה הקרובה לפעולה, שחזרו את המקרה המקורי והוסיפו מקרה גבול. [`AnytypeTests`](https://github.com/davidpovarsky/anytype-swift/tree/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeTests) · [`AnyTypeTests/Emoji/EmojiTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnyTypeTests/Emoji/EmojiTests.swift) · [`AnyTypeTests/Home/HomePathTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnyTypeTests/Home/HomePathTests.swift) · [`AnyTypeTests/Helpers/URLHttpTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnyTypeTests/Helpers/URLHttpTests.swift) · [`AnyTypeTests/Helpers/VersionCompareTests.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnyTypeTests/Helpers/VersionCompareTests.swift)
5. ודאו שההפרש כולל רק את השינוי שלכם. תעדו גרסה, קבצים ובדיקות בפועל.

```sh
git status --short --branch
git rev-parse HEAD
git log -5 --oneline -- "Anytype/Sources/Models"
git diff --check
```

## עץ ברמה העליונה

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .githooks/  (2)
  .github/  (31)
  AGENTS.md
  AnyTypeTests/  (70)
  Anytype/  (2232)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (13)
  AnytypeWidget/  (49)
  Distribution/  (1)
  Modules/  (3134)
  Scripts/  (6)
  Tools/  (10)
  docs/  (42)
  fastlane/  (17)
  scripts/  (1)
```

## אינדקס לפי שמות ונתיבים

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| בנייה וכלים | 104 | [`.mcp.json`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/.mcp.json) · [`crowdin.yml`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/crowdin.yml) |
| בדיקות | 98 | [`fastlane/FastfileTests`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/fastlane/FastfileTests) · [`AnytypeTests/Info.plist`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeTests/Info.plist) |
| מימוש נוסף | 648 | [`Anytype/Sources/Helpers/Debouncer.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Helpers/Debouncer.swift) · [`Anytype/Sources/Helpers/MathHelpers.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Helpers/MathHelpers.swift) |
| מודלים וחוזים | 466 | [`Anytype/Sources/Models/ImageSide.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Models/ImageSide.swift) · [`Anytype/Sources/Models/CommonError.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Models/CommonError.swift) |
| רכיבי ממשק | 118 | [`AnytypeWidget/AnytypeWidget.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeWidget/AnytypeWidget.swift) · [`Anytype/Sources/ApplicationLayer/GlobalEnv/AppInterfaceStyle.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/ApplicationLayer/GlobalEnv/AppInterfaceStyle.swift) |
| מסכים ותצוגה | 694 | [`Anytype/Sources/PreviewMocks/MockView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/PreviewMocks/MockView.swift) · [`Anytype/Sources/Design system/SheetView/SheetView.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Design%20system/SheetView/SheetView.swift) |
| שירותים וגישור | 167 | [`AnytypeNotificationServiceExtension/NotificationService.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeNotificationServiceExtension/NotificationService.swift) · [`Modules/Services/Sources/ServicesDI.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/Services/Sources/ServicesDI.swift) |
| מצב ובקרים | 357 | [`AnytypeShareExtension/ShareViewController.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/AnytypeShareExtension/ShareViewController.swift) · [`Anytype/Sources/Helpers/ViewControllerProvider.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/Helpers/ViewControllerProvider.swift) |
| ניווט ופעולות | 20 | [`Modules/DeepLinks/Sources/DeepLinks/DeepLink.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/DeepLinks/Sources/DeepLinks/DeepLink.swift) · [`Anytype/Sources/CoreLayer/Navigation/UIKitModule.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Anytype/Sources/CoreLayer/Navigation/UIKitModule.swift) |
| אחסון ונתונים | 53 | [`Modules/SharedContentManager/Sources/SharedFileStorage.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/SharedContentManager/Sources/SharedFileStorage.swift) · [`Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift`](https://github.com/davidpovarsky/anytype-swift/blob/ca2f4e8470ece8335e49b0f648155e7953faf08c/Modules/AnytypeCore/AnytypeCore/Utils/AtomicStorage.swift) |

העץ משקף את גרסת המקור שלפני הוספת המדריך. הסיווג האוטומטי הוא כלי איתור. סימוני ההצהרות נלקחו מסריקה טקסטואלית של קובצי מפתח לפי מזהה Git. היקף הבדיקות במדריך הוא המלצה בלבד.
