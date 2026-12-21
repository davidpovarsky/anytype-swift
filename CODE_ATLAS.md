# anytype-swift · מפת קוד וקטלוג מאגר

<!-- code-atlas-live-sync-20261221 -->
## קטלוג חי לענף הנוכחי (`pinkha/torah-functional-ui-single-device-2026-10-18`)

- **מאגר:** `davidpovarsky/anytype-swift` · **ענף:** `pinkha/torah-functional-ui-single-device-2026-10-18` · **בסיס מסונכרן:** `1e1e1f1f3234` · **תאריך סנכרון:** `2026-12-21`
- **סה״כ נתיבים במעקב (אחרי ניקיון):** `5,931` · **תיקיות קוד:** `997`
- **קבצי הקטלוג החי:** [תיקיות מימוש](.github/code-atlas/current/MODULES.md) · [עץ מלא](.github/code-atlas/current/TREE.txt) · [מפתח נתיבים](.github/code-atlas/current/paths.tsv) · [הצהרות קוד](.github/code-atlas/current/symbols.tsv)
- **כללי נקיות וראיות:** [`EVIDENCE_ARCHIVE.md`](EVIDENCE_ARCHIVE.md) · [`.github/workflows/evidence-hygiene-guard.yml`](.github/workflows/evidence-hygiene-guard.yml)

### עץ ברמה העליונה (pinkha/torah-functional-ui-single-device-2026-10-18)

```text
  .agents/  (16)
  .claude/  (127)
  .codex/  (7)
  .editorconfig
  .githooks/  (2)
  .github/  (33)
  .gitignore
  .mcp.json
  .pre-commit-config.yaml
  AGENTS.md
  AnyTypeTests/  (78)
  Anytype/  (2270)
  Anytype.xcodeproj/  (8)
  AnytypeNotificationServiceExtension/  (4)
  AnytypeShareExtension/  (5)
  AnytypeTests/  (13)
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
  Modules/  (3220)
  PROJECT_BOARD.md
  README.md
  Scripts/  (6)
  TASTE_INVARIANTS.md
  Tools/  (10)
  crowdin.yml
  docs/  (47)
  fastlane/  (17)
  scripts/  (1)
```

### התפלגות נתיבים (pinkha/torah-functional-ui-single-device-2026-10-18)

| סוג משוער | כמות | דוגמאות |
|---|---:|---|
| משאבים ונכסים | 1979 | `.claude/hooks/skill-rules.json` · `.claude/logs/.gitignore` |
| מסכים וממשק | 1698 | `.claude/skills/ios-simulator-skill/scripts/common/screenshot_utils.py` · `.claude/skills/ios-simulator-skill/scripts/screen_mapper.py` |
| מימוש | 938 | `.claude/hooks/bash-safety-guard.sh` · `.claude/hooks/branch-protection-pre-edit.sh` |
| מודלים וחוזים | 574 | `Anytype/Sources/ApplicationLayer/AppSceneHandler/AppSceneUrlHandlerModifierModel.swift` · `Anytype/Sources/Models/BlockFields+Fields.swift` |
| שירותים וליבה | 363 | `.claude/skills/ios-simulator-skill/scripts/privacy_manager.py` · `Anytype/Sources/ApplicationLayer/AppConfigurators/Configurators/GlobalServicesConfiguration.swift` |
| תיעוד | 156 | `.agents/agents/dana.md` · `.agents/agents/eitan.md` |
| בדיקות | 135 | `AnyTypeTests/AnytypeTests.xctestplan` · `AnyTypeTests/Chat/ChatInputLinkParserTests.swift` |
| בנייה וכלים | 88 | `.codex/agents/dana.toml` · `.codex/agents/eitan.toml` |
<!-- /code-atlas-live-sync-20261221 -->

## לפני כתיבה ובדיקות

1. בדקו את הענף ואת השינויים המקומיים (`git status --short --branch` ו־`git rev-parse HEAD`).
2. קראו את `AGENTS.md` / `CLAUDE.md` ואת `EVIDENCE_ARCHIVE.md` לפני הוספת קבצים.
3. שמרו על הפרדת Upstream/Downstream; אל תשמרו ראיות, לוגים או `.xcresult` בתוך המאגר (שמרו תחת `/mnt/development/projects/agent-evidence/anytype-swift/` או `.reports/`).
4. ודאו שכל קובץ קוד חדש רשום ב־`Package.swift` / `.xcodeproj` / מניפסט הבנייה המתאים.
