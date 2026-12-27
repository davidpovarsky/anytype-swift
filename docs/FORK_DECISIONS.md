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

## 2026-12-25 — The opening: the launch circle becomes the pages of the icon

- **What:** On a full launch the pulsing circle opens into a page, two more pages slide out behind it, the corners fold
  and the lines appear. One second, and it leaves once `LaunchView` is gone. After 6 s it leaves anyway, and
  `LaunchView` tells the rest. A tap skips it. With Reduce Motion the finished picture only fades in.
- **Why:** Owner request: an opening that suits each app, as in Nook (2026-12-25).
- **Not played:** on return from the background; in a second window; when a link, a widget, a notification or a shortcut
  opened the app (then only the launch colour stays until it is ready); when tests launch the app with arguments, unless
  `-AppOpening` is one of them.
- **Why this way:** a window of its own leaves the app's screens untouched, and Core Animation keeps moving while the
  app's own preparation holds the main thread, where a SwiftUI animation would stand still. The movement starts at
  `willEnterForeground`, because some apps begin that work before `didActivate`.
- **If undone:** also return `LaunchScreen.storyboard` to `LaunchColors/primary` with its dot, or the launch screen
  stays purple.
- **Where:** `AppOpening.swift` (the same file in every iTorah app), `AppOpeningArt+Pinkha.swift`, two lines in
  `AppDelegate`, two modifiers on `LaunchView` in `ApplicationCoordinatorView`.

## 2026-12-26 — Repeated question saves

- **Before:** the ordinary Heart test exercises 25 saves alongside typing and footnotes without presenting the question editor. The authoring UI test exercises one save in a different document.
- **Change:** build the UI test target with `PINKHA_QUESTION_SAVE_STRESS` and select only `testFiftyHebrewQuestionSavesWithKeyboard`. Set `PINKHA_QUESTION_SAVE_STRESS_PAGE` to the freshly prepared disposable Heart Page ID. Ordinary builds omit the method.
- **Why:** one freeze in 24 saves was reported on a Hebrew iPad simulator running iOS 27.2. The question reportedly survived. The sampled waits during keyboard layout and asynchronous rendering are consistent with lock inversion, but do not establish a cycle or its trigger.
- **Preserve:** the test is designed to observe the typed draft, enabled Save and visible keyboard together before a single tap, then sheet disappearance, a newly observed matching row and a responsive Add menu. It does not check cold persistence. The separate in-memory test checks the full collection after every write.
- **Simulator follow-up:** on the first run in the retained app from `121c5133`, the Hebrew study board was visible but the button-only Add query timed out before the first save. The stress test now looks for the menu actions by identifier or exact Hebrew control label and attaches the accessibility tree on timeout. Keep the dedicated Page binding and single Save tap.
- **Observed timing:** six questions appeared in the first save run. After five complete checks, XCTest waited for animation notifications inside Add even though New question appeared. The menu check now starts its own deadline when Add returns. Keep the external watchdog running across synchronous taps, since the test cannot observe a blocked tap itself.
- **Reproduction:** on the same disposable Heart Page with a fresh token, 12 consecutive saves passed all checks. Question 13 appeared on the board, then interaction remained blocked. During keyboard layout the main thread waited for a SwiftUI mutex held by AsyncRenderer. AsyncRenderer waited in a layer opacity update for the CoreAnimation transaction lock held by the main thread. Repeated samples and debugger lock ownership establish a cycle in this run. The initiating app operation and cold persistence remain unverified. No dismissal behavior was changed.

## 2026-12-27 — Close the keyboard before a question sheet locks

- **Before:** tapping Save disabled the whole form while its text field was still focused, then closed the sheet as soon as the save returned. The keyboard went down during those updates, and the app could freeze for good (see the entry above).
- **Change:** Save first ends editing and waits for UIKit's keyboard-did-hide event. Only then does it read the final text, lock the form, save and close the sheet. `PinkhaKeyboardCloser` does the waiting. The look is unchanged.
- **Why:** in the reproduced freeze the main thread was laying out the keyboard window. Keeping form locking and sheet closing out of that moment removes the overlap we control. The lock cycle itself is inside SwiftUI and Core Animation, so this avoids the likely trigger and does not repair the frameworks.
- **Preserve:** do not disable the form, change its focus or close the sheet before the hide event. Read the text after the keyboard closes, since closing can commit typed letters. Going back to typing (also inside resign or right after the hide event) or tapping Cancel stops the save. Swiping the sheet away is blocked from the tap on, so a failed save cannot lose its draft or error. A failed save keeps the text and shows its error. With no on-screen keyboard there is no wait. The five-second limit is only a safety net for a missing event, not a delay to tune.
- **Status (2026-12-27):** built from 54175ce6 and run on an iPad simulator with iOS 27.2. All 10 `PinkhaKeyboardCloserTests` passed. The 50-save test passed twice, 100 saves with no freeze, and all 100 questions were there after a cold start. Before the change the app froze after 19 saves. Moving on to the next question took 9 to 20 seconds in many rounds, always after the board had answered, on a very busy Mac. This is a strong sign and not proof: the freeze is rare, and these runs were on a different Mac than the one that reproduced it. Not tried on a real iPad.
- **Not covered:** the group editor has the same older order and was left alone.
- **Tests:** `PinkhaKeyboardCloserTests` guards the wait and its ways out, not the editor's call to it. The freeze is rare, so only repeated runs of the 50-save test say anything about it.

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

## 2026-12-27 — A question can be added right after opening a footnote

- **Was:** tapping a word with a footnote opens the note without focusing the row. The study board then had no row, so "New question" was disabled.
- **Now:** after a note opens, the editor remembers the row it was opened from, and a new question goes there when nothing is focused or selected. Editing or selecting anything, or leaving the page, forgets it.
- **Limits:** the question is attached to the row, not to the note's text and not to the marked word. Inserting a source, quoting and searching never use the remembered row.
- **Going back:** opening a question from the board now returns to its row. Only the closing board owned the object that performs the jump, so the jump could be dropped without a message; the jump now keeps that object until it ends.
- **Not under the title bar:** `revealBlock` counts the title bar as covered, so a jump up the page stops with the row below the bar. Before, the row stopped behind it. A row taller than the free space is not moved once a line of it shows, and otherwise starts at the top; aligning its bottom hid its first line and made two calls undo each other (`EditorRevealOffsetTests`).
- **Rejected:** focusing the row on the tap, because the keyboard would open every time a note is read.
- **Guard:** `testQuestionAfterFootnoteTapKeepsItsRow` in `PinkhaAuthoringAcceptanceUITests`. It passed on an iPad simulator (iOS 27.2); it failed there without the jump fix and again without the title bar fix.

## 2026-12-27 — A replaced title moves to its new side while it is typed

- **Was:** alignment was applied only when the row was displayed again, so an English title replaced by a Hebrew one stayed on the left until the page was reopened.
- **Now:** after the whole title is replaced, cut or cleared, a Hebrew first letter moves it at once. Other text moves after its first word, and the side is settled when editing ends.
- **Price:** a one-word title that does not start in Hebrew moves only when editing ends.
- **Do not break:** ordinary typing never decides again, a chosen alignment wins, and text that the keyboard is still composing is left alone.
- **Rejected:** deciding on every key (the title jumps while typing); deciding from one Latin letter (detection only guesses).
- **Caret:** the new letters take over the old title's left-to-right paragraph, so the caret of a Hebrew title stood before its first word. The paragraph now follows its own text again, as after reopening. Only display attributes change; they are not saved.
- **Guard:** the four title replacement tests in `PinkhaTextDirectionUIKitAdapterTests`.

## 2026-12-27 — Built-in types and properties are shown in Hebrew

- **Was:** the engine stores names such as "Page" and "Creation date" in English inside every space, and the screens showed them as stored. Only an empty Tag was translated (entry above).
- **Now:** `PinkhaBuiltInName` translates them when shown, by their stable key, and only while the stored name is still the engine's own. `PinkhaBuiltInNames.xcstrings` holds the engine's name and the Hebrew one. Screens use `displayName` or `displayTitle`; Tag goes through the same function and keeps Anytype's translations in other languages.
- **Do not break:** `name`, `title` and `pluralName` stay as stored. Search, sorting, saving, sync, comparison, import and export use them.
- **Searching:** lists that are filtered on the screen, including the types in search, a type's channels, Set sorting and widget lists, find both the shown name and the stored one (`matchesSearch`). The engine's own search knows only the stored English name, so the Hebrew name of a type does not find it there.
- **Limits:** a found built-in name is shown without the search highlight, which marks the stored text. A user who renames something back to exactly the engine's name sees the translation. If the engine changes a name, it is shown in English until the catalog is updated.
- **Rejected:** writing Hebrew names into the space, because they would sync to other devices and languages.
- **Guard:** `BuiltInDisplayNameTests`.

## 2026-12-27 — Screens show a name or a plain text, never an id

- **Problem:** where the engine has no name, its id is kept in the name field, and the screens printed it: properties, types, collections, chosen options, linked documents, authors, imported documents and sources without a label. In a Set, a removed grouping property showed its key.
- **Choice:** the change is only in what is drawn. `AnyNativeDisplayName` takes the option's name from the property's own definition, and otherwise shows a plain text such as "Property without a name". Imported documents are numbered, because the import record holds only ids.
- **Sources:** `TorahReadableIdentity` keeps a reference that can be read ("Genesis 1:1") and hides only a machine id. Rows on the screen use `screenLabel`; exports, search and comparison keep `label`, where sources without a name must stay different from each other.
- **Must not change:** the stored name still falls back to the id, because saving and comparing use it. The value editor still shows the exact text, or saving would replace ids with names.
- **Study board:** its lists draw `screenTitle` and `screenLabel`, while its search, sorting, copying and export keep the stored names, so searching by an id still works. Topics that look the same get their provider and then a number.
- **Limits:** linked documents show a count, not titles; other members of a space show as "Space member", because the engine gives only their account.
- **Guard:** `AnyNativeDisplayNameTests`, `PinkhaBoardScreenNameTests`.

## 2026-12-27 — VoiceOver names for the search, create and sync buttons

- **Was:** these buttons show only an icon, so VoiceOver read the icon file name, or a random identifier for the sync dot.
- **Now:** they use the existing texts for search, create object and the current sync state. Nothing visible changed.
- **Guard:** `SyncStatusAccessibilityTests` for the sync button.

## 2026-12-27 — Object property tests retain the first selection until requested

- **Was:** the search and review tests sent the selection as soon as the reader subscribed. A `PassthroughSubject` could drop it before the reader asked for a value.
- **Now:** the test publisher keeps the latest selection like the app’s `@Published`. Only `nil` means the snapshot is pending. An empty list counts.
- **Rejected:** waiting longer cannot recover a dropped value.
- **Guard:** `testDeferredSelectionReplaysLatestSnapshotOnFirstDemand` withholds demand. Search and review must still wait for the first snapshot.

## 2026-12-27 — Keep older unit tests aligned with the app

- **Was:** English literals, incomplete document and provider fixtures, and updates sent before demand obscured real failures.
- **Now:** Check localized output and inherited layout direction, supply the original inputs and observe the actual operation boundaries.
- **Rejected:** longer waits, skipped checks and changing the app to match a stand-in.
- **Guard:** Keep exact titles, identities, cancellation, ordering and recovery checks. A repeated MiniApps journal open must still succeed.

## 2026-12-27 — Check inherited direction and completed document opens

- **Was:** Tests read direction before UIKit propagated the change and could cancel a successful open while its readback was in flight.
- **Now:** Mount the rows, update traits synchronously and track the open task through its final session checks.
- **Rejected:** Forcing descendant views or extending the deadline would hide regressions.
- **Guard:** Check mirrored columns, marker reuse, zero writes after cancellation and exactly one verified write on remount.

## 2026-12-27 — More than one add-on result per document

- **Was:** an existing receipt folder blocked later requests. Two identical results at one caret could also be acknowledged after a single insertion.
- **Now:** reuse the document’s folder. The check rejects a link or file at that folder itself. It does not cover parent paths or the receipt file.
- **Replay:** matching text and marks count only after this request recorded dispatch. Otherwise, if the original changed, keep it and insert the result separately. Previously accepted blocks stay accepted.
- **Rejected:** using the folder as a lock. The coordinator serializes edits and retries waiting windows when the document is free.
- **Text saves:** Heart buffers ordinary text for three seconds and sends the text event only to other sessions (`core/block/editor/stext/text.go:27,264–321`). `ObjectShow` reads without flushing (`core/block/service.go:374–386`). Before a fresh write, wait for the open and native text and marks to agree. After dispatch, recheck only while the exact old row remains. Each wait backs off for up to ten seconds. The document listener applies the confirmed text and reloads the row only if its text and marks still match the original at delivery.
- **Rejected:** forcing a flush by opening the object again or issuing an empty field edit. Opening can change layout and session state. A field edit runs mutation hooks.
- **Recovery:** an uncertain write is reread once per page opening or scene activation; a failure before any write is retried by the next sync. Rereading works without ending editing, asking for confirmation or showing an alert. Exact readback can settle the request. An uncertain write stays pending. An interactive failure can show an existing message without a file path if the editor is still current. A first alert is not guaranteed.
- **Guard:** `PinkhaMiniAppsHeartDispatchTests` covers buffered drafts, delayed and conflicting reads, local event delivery, replay and the coordinator’s recovery decision. The waiting-window test checks the set of editor identifiers returned on completion. It does not mount windows. `PinkhaMiniAppsNativePreparationTests` exercises the open document and native writes.
- **Limits:** the final read and Heart write are separate. The delivery check only sees drafts already in the document. If the app dies after recording dispatch but before writing, a second request with identical text at the same caret can look like proof of the first write. Inserting inside a footnote link can split its mark.

## 2026-12-27 — A darker purple for the opening in dark mode

- **Choice:** the owner asked for the same opening on a darker purple in dark mode. Light mode is unchanged.
- **How:** the launch screen and the opening read one colour, `LaunchColors/opening`, so they cannot drift apart and flash.
- **Limit:** both follow the system appearance, not a theme chosen in the app, because iOS draws the launch screen before the app runs.

## 2026-12-27 — The app is called Ktavim (כתבים)

- **Was:** the name Pinkha stood under the icon, in the opening, in exported files without a title, in the PDF details and in the name given to add-ons and paired devices. Two Hebrew texts said פנחס.
- **Choice:** the owner chose כתבים, written Ktavim in English and in code.
- **How:** `PinkhaName.app` in `PinkhaNames.xcstrings` is the only place in code. iOS reads the name under the icon by itself, so `Info.plist` and the English and Hebrew `InfoPlist.strings` repeat it.
- **Must not change:** bundle ids, signing, the App Group, and every stored or shared name that contains "pinkha": block and property keys, `pinkha-anchor:` links, UserDefaults and Keychain keys, the `Pinkha` folder in Application Support, `X-Pinkha-*` headers, protobuf names and contract strings. Renaming them would cut existing documents off.
- **Next:** module, file and type names are renamed separately, after the open branches are merged.
- **Guard:** `PinkhaNamingTests`.

## 2026-12-27 — One Hebrew word for a space

- **Choice:** the owner chose "מרחב". "ערוץ" is no longer used for it. Keys, English texts and names saved inside a space are unchanged.
- **How:** each of the 32 sentences was rewritten by hand, because gender, construct forms and prefixes differ.
- **Guard:** `PinkhaSidebarWordingTests.aSpaceHasOneName` fails if an upstream text brings the other word back.

## 2026-12-27 — The latest jump on a page wins

- **Was:** questions, footnotes and the outline cancelled only their own older jump, so an older one of another kind could finish last and scroll away.
- **Now:** every jump takes a number from the editor when the learner asks for it, and stops silently once a newer number exists.
- **Late endings too:** an older jump that fails after a newer one began shows no error, and a late Sources request does not open its screen.
- **Also:** a table cell and the current chapter are measured without the part of the page behind the title bar.
- **Tables:** the original table layout did not answer for a single cell, so a jump into a table timed out. It does now, and the jump shows the first line of the cell.
- **Tests:** the header screenshots were blank, because `layer.render` leaves hosted SwiftUI content out. They now draw the real hierarchy.

## 2026-12-27 — Small screen fixes

- **Home page pictures:** "Tasks" and "Idea" were drawn into the artwork. They were removed from the PDF files and are now text in the language of the app, on mirrored pictures in Hebrew. **Rejected:** separate Hebrew artwork, which would need new drawings for each language.
- **Greyed buttons:** "New question" and "Collect a source" say what is missing.
- **Unlink:** sources that look the same on screen are numbered in lists with an unlink button. Stored names do not change.
- **Deleted property:** shown only after the properties have loaded.
- **Storage row:** the usage bar is hidden when there is no remote limit to show.
- **Search tip:** hides the results until it is dismissed.

## 2026-12-27 — The first tap on an empty table row

- **Was:** the first tap only filled the row. The caret came with the second tap. The request was made after the engine had answered, when the new cell could already be on the screen. The table also measures every cell before showing it, and the measured cell took the request.
- **Now:** the request is made before the row is filled, measuring leaves it alone, and a table update does not drop it while the cell is still missing. A new cell gets the table's editing state before its content. Return into an empty row and entering a table from the page use the same way.
- **Guard:** `SimpleTableNewCellFocusTests`.
- **Open:** with the caret inside a table cell, "New question" is still greyed.

## 2026-12-27 — Same names on the study board, and types in the home page picker

- **Study board:** the document sources offered for collecting are numbered like the lists with an unlink button.
- **Home page picker:** built-in types use the shared Hebrew names. Searching there finds a type by the shown name too: the engine searches stored names, so matching types are added after its results.
- **Rejected:** moving the caret of an empty name field to the right in Hebrew. A plain SwiftUI text field does the same with every alignment, so it is the system and not our code.

## 2026-12-27 — The search tip covered the search field

- **Was:** after the tip was given a full background, it also hid the search field and the filter chips until it was dismissed.
- **Now:** the tip sits under the search block and covers only the results. A tap on a chip closes it. No automated test: it is a matter of layer order, checked on the screen.

## 2026-12-27 — A caret that starts elsewhere wins over a new table cell

- **Was:** a table keeps its own caret owner. A tap on the page while a row was being filled, or while the text was being saved after Return, was followed by a jump back to the new cell. The original had the same gap.
- **Now:** `EditorCaretMoveWatch` hears when any other text view begins editing, and the waiting request is given up. Typing on in the old row while the new one is made does not count, because fast typing after Return belongs in the new cell. **Rejected:** one caret owner for the page and its tables, which would change the original assembly.
- **Original files touched, for the next upstream merge:** the cursor manager (one stored property), `SimpleTablesTextBlockActionHandler.handleKeyboardAction` (the watch), `HomepageSettingsPickerViewModel.search` (one call that adds the types), `UnifiedSearchView` (the tip). The logic is in `Pinkha/Editor/EditorNewRowFocus.swift` and `Pinkha/Naming/HomePickerNames.swift`. After a merge, check that table keys still only move the caret.
- **Guard:** `SimpleTableNewCellFocusTests`, `SimpleTableTextPersistenceTests`, `HomepageSettingsPickerSearchLifetimeTests`.
