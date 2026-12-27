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

## 2026-12-23 — Study board and footnotes may save in ordinary documents

- **Decision (owner approved):** the owner of an ordinary Heart editor stays read-only except for two named saves, `EditorDocumentAuthoringSave.studyBoard` and `.footnote`. Each has a closed list of native calls; neither list contains a text write.
- **Why it is safe beside typing:** typing in ordinary documents has no owner, so the saves cannot be ordered against it. The board writes block fields and one document property, never text. A footnote mark is a native compare-and-set on the exact text, and its body is a new block.
- **Rejected:** a full write owner for ordinary editors, because it would claim to order and drain typing it never sees. Also rejected: permission by native call alone, because naming an edition uses the same call as the board.
- **Still refused:** naming or restoring an edition, export snapshots (allowed since 2026-12-24, see below), quoting from the board into the text, and quick ideas.
- **Guard:** `EditorOrdinaryReadOnlyAccessTests`, and `EditorOrdinaryConcurrentSaveTests` against the real Heart.

## 2026-12-24 — Moving a heading in an ordinary document moves its whole chapter

- **Decision (owner approved):** in ordinary documents the sidebar moves a chapter: the heading and what follows it, up to the next heading of the same or a higher level. Anytype keeps that text as siblings of the heading, so moving only the heading block left the text behind.
- **How:** one original `blockService.move` call with all the block IDs, as the editor's own drag does, so it is one Undo. Heart's invisible page groups are treated as one list. The move is computed again before it runs and refuses if the chapter or its neighbor changed.
- **Limits:** up and down swap with a chapter of the same level. A chosen destination is a heading of the same or a higher level, because landing beside a lower one would cut another chapter in two. Footnote bodies stay at the end of the page.
- **Level and paragraph:** both use the editor's own calls. "Change heading parent" is not offered there: it indents only the heading line, and the level menu does what a learner expects.
- **Rejected:** a write owner for ordinary documents only for these actions; see the 2026-12-23 entry.
- **Unchanged:** documents with a write owner keep their captured single-block commands.
- **Guard:** `PinkhaNativeHeadingChapterTests`, and the chapter step of `EditorOrdinaryConcurrentSaveTests` against the real Heart.

## 2026-12-24 — Pointed Hebrew in the PDF export has its own text layer

- **Problem:** about half of the pointed words copied or searched in an exported PDF came out broken ("בְּרָ כָה"), and ayin under a vowel became U+FB20. PDF readers treat the sliver between a letter and its zero-width vowel point as a word space.
- **Choice:** `PinkhaPDFPointedLine` paints vowel points as outlines where CoreText put them and writes the same characters as invisible text attached to their letter. Runs without points stay whole CoreText runs. Underline strokes are read back from a scratch page, because only `CTLineDraw` leaves the gaps around the points. Monospaced code and slanted fallback fonts keep the plain CoreText path.
- **Joined glyphs:** Arial Hebrew on iOS paints many letters and points as one glyph, copied as a presentation form. It is painted as an outline, and the plain letter and points are written as text.
- **Measured:** compared scalar by scalar in the iOS simulator, 7 of 43 pointed words left the PDF exactly as typed before, and 43 of 43 after.
- **Rejected:** other fonts (every one tried broke words too); `ActualText` on the marked content (PDFKit ignores it); writing the letter before its point, or all points together (every word broke); drawing every glyph separately (Latin words beside pointed text could no longer be found).
- Text colours are now exported to PDF as they already were to Word. Before this the PDF export refused any document that had coloured text.

## 2026-12-24 — Ordinary documents can be exported to Word and PDF

- **Problem:** the export menu refused every ordinary document, because its owner cannot promise that the editor finished saving.
- **Choice:** export only reads. It ends the editing, then reads until the saved text is the text on screen, for up to three seconds, and otherwise says that the edit is still saving. Reads on both sides of the capture must still match.
- **Rejected:** `withExclusiveRead` for a read-only owner, because it promises that edits drained.
- **Guard:** the export step of `EditorOrdinaryConcurrentSaveTests` against the real Heart.

## 2026-12-24 — Search inside a document reads the open text, not Heart's index

- **Problem:** a word that appears several times in a document showed one result. Heart's search finds documents and returns one best excerpt for each of them, and our request asked for one.
- **Choice:** `PinkhaDocumentTextSearch` goes over the text blocks of the open document in order. Vowel points, cantillation, case and typographic quotes are ignored and a maqaf counts as a space, because learners type without points. The search screen is unchanged.
- **Words apart:** if the phrase is not in a paragraph, the paragraph is found when all its words are there.
- **Rejected:** a higher limit on the engine's search (it limits documents, not matches inside one); Foundation's diacritic-insensitive comparison (it leaves Hebrew points in place); an index of our own (nothing to keep in step with the editor).
- **Guard:** `PinkhaDocumentTextSearchTests`, `PinkhaNativeDocumentSearchTests`.

## 2026-12-24 — Names and texts of our features live in catalogs, not in code

- **Names:** `PinkhaName` + `PinkhaNames.xcstrings` (PinkhaKit) hold every feature name; sentences take the name as `%@`. "MiniApps" is now "Add-ons" (תוספים) and the assistant is "Navon" (נבון), as in Maayanot. The study board had two Hebrew names (לוח סוגיה in the menu, לוח הלימוד on the screen); the second one stays.
- **Texts:** about 1,100 inline Hebrew/English pairs moved unchanged to `PinkhaTexts.xcstrings`, read through `PinkhaText`. Code shows the English key.
- **Icon:** `PinkhaMiniAppsHostStrings.symbol`. Anytype's own `extension-puzzle` was compared and ruled out for now: it is a filled glyph and looks heavy beside the bar's thin outlines. The grid was replaced because Anytype uses it for the gallery view.
- **Rejected:** `String.LocalizationValue` for these texts, because it groups digits by locale and would have changed existing numbers.
- **Left in code on purpose:** names saved inside a user's Space (types and properties such as חידוש, מאמר), because changing them does not rename what was already saved.

## 2026-12-27 — A Hebrew first letter decides the direction of a text

- **Was:** the direction followed the detected language of the whole text. Detection guesses on short mixed text: "בדיקת RTL Stage 1" is reported as Danish with a confidence of 0.19, so that title sat on the left.
- **Now:** if the first letter is Hebrew, the text is right to left. Digits, punctuation, points and emoji before it are skipped. Everything else keeps language detection, so "iPad בדיקה" is still right to left. An alignment chosen by hand always wins, and nothing is written to the document.
- **Where:** `PinkhaWritingDirectionPolicy.beginsWithHebrewLetter`, used by `detectedDirection` (titles, paragraphs, list markers, export) and by the native editor's own copy of the detection. Keep them on the same rule.
- **Price:** an English paragraph that opens with a Hebrew word is right to left.
- **Rejected:** the first letter alone for every text, because Hebrew that opens with an English word would move to the left.
- **Guard:** `PinkhaWritingDirectionPolicyTests`, `PinkhaTextDirectionUIKitAdapterTests`.

## 2026-12-27 — The empty Tag property is shown in the app's language

- **Was:** under the title, an empty built-in property shows its name, and Heart names it "Tag" in English.
- **Now:** `PropertyItemModel.featuredPlaceholderName` shows the existing translation (`Loc.tag(1)`) for the built-in key while the name is still "Tag". A renamed property keeps its name; stored data is unchanged. Languages that have only a counted form keep "Tag".
- **Not covered:** other built-in properties, and the name in the property list, still come from Heart in English.
- **Guard:** `PropertyFeaturedPlaceholderNameTests`.

## 2026-12-27 — Built-in types and properties are shown in Hebrew

- **Was:** the engine stores names such as "Page" and "Creation date" in English inside every space, and the screens showed them as stored. Only an empty Tag was translated (entry above).
- **Now:** `PinkhaBuiltInName` translates them when shown, by their stable key, and only while the stored name is still the engine's own. `PinkhaBuiltInNames.xcstrings` holds the engine's name and the Hebrew one. Screens use `displayName` or `displayTitle`; Tag goes through the same function and keeps Anytype's translations in other languages.
- **Do not break:** `name`, `title` and `pluralName` stay as stored. Search, sorting, saving, sync, comparison, import and export use them.
- **Searching:** short lists that are filtered on the screen find both the shown name and the stored one. The engine's own search knows only the stored English name, so the Hebrew name of a type does not find it there.
- **Limits:** a found built-in name is shown without the search highlight, which marks the stored text. A user who renames something back to exactly the engine's name sees the translation. If the engine changes a name, it is shown in English until the catalog is updated.
- **Rejected:** writing Hebrew names into the space, because they would sync to other devices and languages.
- **Guard:** `BuiltInDisplayNameTests`.
