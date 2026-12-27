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

## 2026-12-27 — Typing during slow saves

- **Keep the original editor.** A failed first fill resets the row and can discard queued letters. Skipping that reset let a queued edit or later defocus overwrite a peer fill after rollback. Preserve Undo, row identity and fresh typing after a move.
- **Rare confirmed loss.** Releasing the row and handler during a save can drop the last queued edit. Retaining the handler and comparing snapshots could reject fresh input, overwrite Undo, replace a changed block, bind another row or recreate a dismissed placeholder. A stored rollback target also swallowed a fresh key after a move. Recovery needs a document-scoped owner for pending drafts and conflict checks before saving.
- **Coverage.** Keep the mixed Hebrew typing, queue, rollback and acknowledgement tests. First-fill loss, row release and Backspace merge are opt-in probes that fail today; they describe open bugs, so do not make them pass by weakening them.
- **Run on an iPad simulator, iOS 27.2, 2026-12-27.** The ordinary typing tests pass, and typing during saves against the real Heart loses nothing. The three probes fail as described: text queued behind a failed first fill is never submitted; a row released during a save drops the queued edit; and a Backspace merge is overwritten when another edit of the upper row is still queued, so the merged line is gone after reopening. A merge with one running save and nothing queued is kept. Saves were held or failed on purpose; how often this happens in real use is not known.

## 2026-12-27 — Backspace while the upper row is saving

- Backspace waited only for the lower row. A queued whole-text save of the upper row could run after Merge and erase everything just joined, even after reopening.
- Backspace resubmits the lower row’s pending nonempty text through its original queue before capturing the wait. Mention removal uses that queue too. Code rows capture their text at the edit and use a queue supplied by the builder.
- The ordinary handler gives the participating queues two seconds in total to finish cleanly. A failed or deferred write during the wait, a changed queue revision or an expired command cancels the action. An upper row that looked empty while saving needs another press. With no previous text row, the original deletion of the current row still requires a clean save.
- Before dispatch, check the source model, parent, document text, edit permission and live input, including marks, selection, focus and window. Check the same predecessor and its expected saved text. Other text models without a row queue use the block ID and text after the lower row drains. If the trailing row materializes during that drain, check the pair immediately and proceed only if already clean and current.
- Typing during a pending save can cancel the join. With clean rows, type-ahead holds letters immediately. Repeated structural Backspaces are consumed, but Backspace after a held letter edits that input. The watchdog can revoke an undispatched command. Dispatch starts a separate ten-second timer for a text Merge. The ordinary three-second watchdog cannot release keys during that call. Completion uses the existing focus handling. If the call stalls, the ten-second timer replays held keys once without retrying Merge. The original caret request stays in place.
- **Open.** Held letters can replay before the upper row refreshes after Merge returns. A failed Merge can leave focus there. IME input bypasses the hold, code rows do not report focus to it, and Backspace does not resubmit an empty lower row’s failed save.
- The wait belongs outside both queues in `TextBlockActionHandler`. The direct `KeyboardActionHandler` probe deliberately holds the upper save until it sees Merge. Waiting there would deadlock that probe. It remains a diagnostic of the unguarded call.
- This covers live rows in one editor. Another device, another window, direct formatting writes and a released upper row are outside the check. Heart has no atomic text precondition here.
- Guards include `PinkhaRowMergeWaitTests`, `EditorRowMergeTests` and the disposable Heart test `testQueuedUpperTextSurvivesBackspaceReopenUndoAndRedo` for pointed Hebrew across reopen, Undo and Redo.
- **Checked** on an iPad simulator (iOS 27.2): the Heart test passed, and so did the screen test `testMiddleSplitMergeUndoRedoAndColdReopen` (split, merge, Undo, Redo, cold reopen). Not checked on a real device.
