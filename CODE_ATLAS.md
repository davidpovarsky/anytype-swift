# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`codex/chatgpt-wave15-shared-20261121`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `codex/chatgpt-wave15-shared-20261121` · **בסיס מסונכרן:** `19156d1b2ca1` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `9,291` · **תיקיות קוד:** `1,334`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (codex/chatgpt-wave15-shared-20261121)

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .editorconfig
  .gitattributes
  .githooks/  (2)
  .github/  (97)
  .gitignore
  .mcp.json
  .pre-commit-config.yaml
  AGENTS.md
  AnyTypeTests/  (108)
  Anytype/  (2317)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (14)
  AnytypeWidget/  (49)
  CLAUDE.md
  Distribution/  (1)
  EVIDENCE_ARCHIVE.md
  GEMINI.md
  Gemfile
  Gemfile.lock
  LICENSE.md
  Libraryfile
  Makefile
  Modules/  (3597)
  NativeApp/  (11)
  PROJECT_BOARD.md
  PinkhaStage1Acceptance/  (10)
  README.md
  Scripts/  (7)
  TASTE_INVARIANTS.md
  Tools/  (1813)
  crowdin.yml
  docs/  (1062)
  fastlane/  (17)
  scripts/  (1)
```

### התפלגות נתיבים (codex/chatgpt-wave15-shared-20261121)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| משאבים ונכסים | 2739 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 2048 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 1460 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| שירותים וליבה | 1395 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| מודלים וחוזים | 643 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| בדיקות | 476 | `AnyTypeTests/AnytypeTests.xctestplan` · `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` |
| תיעוד | 332 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בנייה וכלים | 198 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
