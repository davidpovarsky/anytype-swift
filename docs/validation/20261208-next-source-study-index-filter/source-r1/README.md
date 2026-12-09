# Saved-source index filtering

The existing Study index lists every collected capture and already supports direct selection. It lacks text filtering when a group is large. This change adds a transient query and reuses PinkhaResearchBoardProjection's original label, edition-title and retained-text matching.

## Behavior

- The original collected order, UUIDs, saved navigation positions, exact capture bytes and full input remain unchanged.
- Link-only matches remain visible and disabled. Another topic is not added to the study.
- All query terms must match the same source, including terms in different original display fields.
- Empty and whitespace queries immediately return the existing array without parsing source titles.
- Search results are only a view. Selection still consumes the original index and rereads the complete unfiltered group through the original authorized workspace path.
- A change to any hidden member or the source generation still invalidates the selection.
- The existing native List gains Hebrew/English search, result count, no-match text and Clear search. A new index resets the query.
- No matcher, provider, canonical store, editor, source identity or global index is introduced.

## Source and ownership

Base7fd2ad059e3a14241f4e1aded4a9ab7a79637be8 is ahead4/behind0 of shared83eac610282470663ef9ae493070ee4576f07d49. Research explicitly handed these four Study paths to Root; only three are changed. WorkspaceModel/View/Editors and provider ownership stay with the original owners. All product files are downstream Pinkha files. Existing session and state-machine bytes are identical.

## Validation

Seven meaningful XCTest methods were added to the original navigation test file: cross-field matching, Hebrew/Unicode and byte identity, exclusion of opaque provider/provenance fields, clear/whitespace behavior without changing authority, disabled link/other-topic authority, hidden-member/generation invalidation, and4096-capture navigation. All ten previous navigation test methods and original helpers are retained.

Source inverse and unchanged-boundary checks executed on GCP. Swift compilation, all17 navigation tests, the original Study tests, mounted App search, keyboard/RTL, permission changes and iPad/iPhone behavior are NOT_RUN for this change. Source preparation alone does not close the task or establish App acceptance.

No Mac build or Native run was started by this source author. Use the existing original native controls on an authorized Mac after current ownership and resource admission.
