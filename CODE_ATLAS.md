# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`sync/gcp-preserve-20261221/otz-sdk03-single-mac-1219`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `sync/gcp-preserve-20261221/otz-sdk03-single-mac-1219` · **בסיס מסונכרן:** `7d2ac27cfcca` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `7,657` · **תיקיות קוד:** `1,106`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (sync/gcp-preserve-20261221/otz-sdk03-single-mac-1219)

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .editorconfig
  .gitattributes
  .githooks/  (2)
  .github/  (69)
  .gitignore
  .mcp.json
  .pre-commit-config.yaml
  AGENTS.md
  AnyTypeTests/  (103)
  Anytype/  (2360)
  Anytype.xcodeproj/  (9)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (20)
  AnytypeWidget/  (49)
  CLAUDE.md
  Dependencies/  (37)
  Distribution/  (1)
  EVIDENCE_ARCHIVE.md
  GEMINI.md
  Gemfile
  Gemfile.lock
  LICENSE.md
  Libraryfile
  Makefile
  Modules/  (3271)
  OriginalEditorFramework/  (23)
  OriginalEditorFrameworkTests/  (1)
  PROJECT_BOARD.md
  PinkhaStage1Acceptance/  (9)
  README.md
  Scripts/  (18)
  TASTE_INVARIANTS.md
  Tools/  (971)
  crowdin.yml
  docs/  (519)
  fastlane/  (17)
  scripts/  (1)
```

### התפלגות נתיבים (sync/gcp-preserve-20261221/otz-sdk03-single-mac-1219)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| משאבים ונכסים | 2539 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 1841 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 1483 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| מודלים וחוזים | 617 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| שירותים וליבה | 515 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| תיעוד | 268 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בדיקות | 253 | `AnyTypeTests/AnytypeTests.xctestplan` · `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` |
| בנייה וכלים | 141 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
