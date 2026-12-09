# Original leading-action owner lifetime

The original row records its input action owner, but the original leading view previously reused an existing control whenever the block ID and visual style were equal. The leading-style models deliberately exclude action closures from equality through EquatableNoop. Consequently, replacing a row owner without changing its visual style could leave the mounted checkbox, checkable title, toggle or callout calling the previous owner's action. A weak previous owner could make the mounted action stop responding.

This change passes the original row's already computed `!sameInputOwner` decision to a defaulted `forceActionRefresh` argument in the existing leading view. An owner transition rebuilds the original control through the original builder. The same owner, block and style keep the same control. Existing style changes and block-ID changes still rebuild normally.

## Scope and provenance

- Base: davidpovarsky/anytype-swift, 83eac610282470663ef9ae493070ee4576f07d49.
- Isolated branch: codex/chatgpt-wave15-next-leading-action-lifetime-20261208.
- Task: 1221274721566435, child of the original UI/RTL task 1221014094580415.
- Root exact source allocation: f752eb0a882d714a613b1924e5445a5ee25d42efef933557dd7b452223bbca33.
- Completed bounded three-host owner observation: ca1804aab5d3c19c77b720391b18fbd036f03a82624fad4757eb2047fee5647a. Unknown registrations remain protected; no general ownership release is inferred.
- Upstream develop observed at 7f4faf14b1d14274564a182c223d408527ce028f. All existing local changes in the two original views are preserved.
- The two existing view files are UPSTREAM_OWNED. This narrow original owner-lifetime hook is expressly authorized by the current owner instructions and Root's exact allocation. A downstream-only adapter cannot update the private row/leading-view ownership boundary. This record is the scoped exception; it does not authorize other original producers.
- The new fixture is downstream test coverage in the existing AnytypeTests synchronized folder and existing Anytype.app test host. No project or test-host change is made.
- Root's current grant explicitly requests XCTest, so the fixture uses XCTest despite the repository test guide's general preference for Swift Testing.

## Original behavior exercised by the fixture

The same fixture is pinned identically to the baseline and candidate. It contains 15 App-hosted test methods:

1. Checkbox replacement owner with equal block/style.
2. Checkable title replacement owner with equal block/style.
3. Toggle replacement owner with equal block/style.
4. Toggle-header replacement owner.
5. Toggle-header-2 replacement owner.
6. Toggle-header-3 replacement owner.
7. Callout replacement owner.
8. Same-owner model echo keeps the identical mounted control for all seven actionable styles.
9. A retired previous owner deallocates while the current checkbox action remains usable.
10. Identified-owner to legacy nil-identity to identified-owner transitions.
11. Legacy nil identities with a changed original EditorCursorManager context.
12. Repeated owner transitions on one original title row.
13. Owner replacement delivered through the original reset publisher.
14. A same-owner checkbox visual-state change still rebuilds the original control.
15. A different block ID with the same owner still rebuilds the original action.

The fixture creates a real window in an active scene provided by the existing application host, mounts the original TextBlockContentView, finds its actual current UIControl and sends its real touchUpInside action. It checks callback delivery, real control identity, attachment and the retired owner's lifetime. It neither recreates the editor nor replaces the original view builders or marker rendering. It does not promise that a separately retained, detached UIControl cannot be invoked programmatically. Existing geometry and writing-direction fixtures are unchanged.

## Validation status

Whole-byte inverse checks verify that the production delta is exactly two substitutions in TextBlockLeadingView and one substitution in TextBlockContentView. Static source and Git-byte checks are provenance checks, not execution of Swift or UIKit.

- Swift compilation: NOT_RUN.
- App-hosted fixture: NOT_RUN.
- Existing geometry/direction fixtures: NOT_RUN here; source unchanged.
- Device, full-App acceptance and TestFlight: NOT_RUN and not authorized by this source allocation.
- Native allocation: zero. Source allowance remains 160 MiB disk / 256 MiB RAM.

Actual App-host execution requires the original App owner's coordinated build admission. The source grant does not transfer ownership of the export writer, App producer, Properties, SDK, storage producers, or shared branch.
