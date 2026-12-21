# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`codex/anytype-miniapps-bridge-20261123`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `codex/anytype-miniapps-bridge-20261123` · **בסיס מסונכרן:** `4ce34f33ae51` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `9,336` · **תיקיות קוד:** `1,339`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (codex/anytype-miniapps-bridge-20261123)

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
  AnyTypeTests/  (109)
  Anytype/  (2323)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (15)
  AnytypeWidget/  (49)
  CLAUDE.md
  Config/  (4)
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
  PinkhaStage1Acceptance/  (11)
  README.md
  Scripts/  (7)
  TASTE_INVARIANTS.md
  Tools/  (1823)
  crowdin.yml
  docs/  (1080)
  fastlane/  (17)
  scripts/  (5)
```

### התפלגות נתיבים (codex/anytype-miniapps-bridge-20261123)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| משאבים ונכסים | 2752 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 2049 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 1477 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| שירותים וליבה | 1397 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| מודלים וחוזים | 643 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| בדיקות | 479 | `AnyTypeTests/AnytypeTests.xctestplan` · `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` |
| תיעוד | 337 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בנייה וכלים | 202 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
