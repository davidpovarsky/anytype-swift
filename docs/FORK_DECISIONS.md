# Fork decisions

Deliberate differences from upstream and the reasons for them. Read this before
changing or reverting existing behavior. Started with the upstream merge of
2026-12-22 (`a5f2c1ddff`); earlier decisions are not collected here.

## Two v0.51.17 Heart calls are compiled out for the custom Heart
- **What:** `Modules/ProtobufMessages/Package.swift` defines `PINKHA_HEART_PINNED_V0_51_7` for custom Heart builds. It hides `accountGlobalP2PSet` and `deviceSetHidden` in `Sources/Generated/service+invocation.swift`.
- **Why:** the merged Swift code targets middleware v0.51.17, but the custom Heart does not export these two functions.
- **If undone:** the app no longer builds with the custom Heart. Regenerating the protobuf code drops the guard, so add it again. Remove it once the custom Heart exports both calls.
- **Guard:** the custom Heart app build; there is no unit test.

## Open, for the owner: middleware version
Upstream's `Libraryfile` names v0.51.17, while `Tools/PinkhaNativeDerived/build_custom_heart.py`
accepts only v0.51.7-nightly.20261014.1 and refuses. Either port the Heart patches or keep the old pin.

## 2026-12-23 — Study board: two tabs, learners' wording

- **Decision (owner approved):** the board has two tabs, sources and questions. Comparisons, references, questions on the sources and related documents are in the "⋯" menu. Search, filters and quotations appear only when there is something to act on. Sources already linked in the document are added with one tap.
- **Rejected:** the combined "לוח סוגיה" tab with two iPad columns. It repeated the other two tabs and showed an empty board as rows of disabled actions.
- **Wording:** Hebrew follows Torah articles and Sefaria: "הוספת מקור", "מראי מקומות", "קושיות ותירוצים", "צריך עיון", "מיושבת", "היכן כתבתי על זה", "שינויי נוסח". Rejected: technical terms such as "לכידה", "סבב", "רשומה", "זהות קנונית", "קבוצת המקורות".
