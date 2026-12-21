# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`codex/chatgpt-wave15-v3-shira-ui-next-integration-20261213`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `codex/chatgpt-wave15-v3-shira-ui-next-integration-20261213` · **בסיס מסונכרן:** `263926a297d0` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `17,317` · **תיקיות קוד:** `2,323`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (codex/chatgpt-wave15-v3-shira-ui-next-integration-20261213)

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
  AGENTS.md
  AnyTypeTests/  (91)
  Anytype/  (2444)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (199)
  AnytypeWidget/  (49)
  CLAUDE.md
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
  Modules/  (4370)
  NativeApp/  (12)
  PROJECT_BOARD.md
  PinkhaStage1Acceptance/  (15)
  README.md
  Scripts/  (15)
  TASTE_INVARIANTS.md
  Tools/  (7950)
  crowdin.yml
  docs/  (1715)
  fastlane/  (17)
  source-carriers/  (136)
```

### התפלגות נתיבים (codex/chatgpt-wave15-v3-shira-ui-next-integration-20261213)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| שירותים וליבה | 5403 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| משאבים ונכסים | 3468 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 2638 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 2374 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| בדיקות | 1279 | `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` · `AnyTypeTests/Chat/DiscussionMessageCountObserverTests.swift` |
| מודלים וחוזים | 1053 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| תיעוד | 760 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בנייה וכלים | 342 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
