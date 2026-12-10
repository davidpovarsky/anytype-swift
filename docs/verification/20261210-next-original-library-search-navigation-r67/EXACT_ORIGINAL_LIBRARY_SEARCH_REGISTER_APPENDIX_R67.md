

## 2026-12-10 — Original Library Search navigation (R67)

This original consumer continuation adds “Search this space” to the existing
Library surface. The two production changes are confined to
PinkhaAuthoringSidebar.swift and PinkhaAuthoringNativeHost.swift; two new
AnytypeTests fixtures exercise the same production action and navigation
lifetime types. The complete current register prefix and earlier source
deliveries are preserved.

The rendered Search action captures the original Sidebar object and Library
visit before admission. Search and Recent Open/Edit share the original exclusive
request state. The Host validates the original current account, Space, document,
scene and native navigation Context. Both layouts leave the Library: compact
navigation waits for the matching real sheet dismissal; wide navigation requires
the original uncovered Context. Dispatch is consumed before invoking the
existing PageNavigation.openSearch Void callback.

The existing SpaceHub owns current-Space seeding, unified or fallback search,
result navigation and Back. This change creates no search provider, index,
Coordinator, native authority, search-close acknowledgement or automatic retry.
A later explicit Library reopening creates a new local visit. Earlier Recent
callback bodies and destination behavior remain preserved; the shared rendered
visit check retains their exact identity requirements.

The authored fixtures contain 41 methods (21 navigation and 20 presentation
lifetime methods), including saved actions across close/reopen, actual overlay
identity, conflicting Recent/Search admission, raw UTF-8 scope changes,
consume-before-callback reentrancy and deterministic suspended callback cases.
All 36 prior Library fixture methods remain byte exact. These are source-level
fixtures; Swift compilation, App execution, mounted native Context, original
permissions, search results, device behavior and Native acceptance remain
NOT_RUN. No source-only check implies that the original Void callback displayed
or completed search.

The original same-author implementation scope is separate from the frozen
native acceptance candidate. Whole two-consumer inverses, current-source input
bindings and the complete fixture inventory accompany this isolated source
candidate; integration and runtime acceptance retain their separate evidence.
