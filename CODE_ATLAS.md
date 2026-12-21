# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`checkpoint/pro02-sdk016-coherent-20261204-b849ee4`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `checkpoint/pro02-sdk016-coherent-20261204-b849ee4` · **בסיס מסונכרן:** `b849ee4f42da` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `16,544` · **תיקיות קוד:** `2,259`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (checkpoint/pro02-sdk016-coherent-20261204-b849ee4)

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
  AnyTypeTests/  (130)
  Anytype/  (2373)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (23)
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
  Modules/  (4072)
  NativeApp/  (12)
  PROJECT_BOARD.md
  PinkhaStage1Acceptance/  (14)
  README.md
  Scripts/  (7)
  TASTE_INVARIANTS.md
  Tools/  (7821)
  crowdin.yml
  docs/  (1580)
  fastlane/  (17)
  scripts/  (6)
  source-carriers/  (136)
```

### התפלגות נתיבים (checkpoint/pro02-sdk016-coherent-20261204-b849ee4)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| שירותים וליבה | 5347 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| משאבים ונכסים | 3358 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 2585 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 2216 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| מודלים וחוזים | 1041 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| בדיקות | 947 | `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` · `AnyTypeTests/Chat/DiscussionMessageCountObserverTests.swift` |
| תיעוד | 722 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בנייה וכלים | 328 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
