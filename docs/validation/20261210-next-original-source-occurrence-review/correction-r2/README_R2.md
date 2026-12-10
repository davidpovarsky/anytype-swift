# SourceOccurrences R2: explicit local observation identity

Historical product106b / finalf8e is retained as SOURCE_BLOCKED. The original
parent does not guarantee a separately rendered loading frame. With the same
complete ready input before and after a fast Load, the R1 context key could
compare equal after the local review had been retired.

R2 changes only the original View/presentation file and its App fixture.
The actual onAppear/onChange key now includes a local explicit-retirement
epoch. Load, Stop and disappearance advance that epoch. Acceptance and
invalid-state clearing do not advance it, so accepting idle/failure cannot
cause an observation loop. The observation callback validates the captured
epoch AND complete context against the current context before accepting it.

This is UI notification identity, not a native request ID, account identity,
authorization, persistence acknowledgement or replacement loader. The original
native reread and reveal route, Core indexes and full witness are unchanged.

Four new production-boundary regressions cover the actual changed equality key
for coalesced loading to identical ready input, no invalid-state reaccept loop,
old ready observations after failure/full replacement, and old-epoch callbacks
after explicit retirement. The coalescing regression follows the real
onChange equality gate; it does not force an extra accept(context) call.

All 42 previous method bodies remain byte-exact. The current inventory is
20 new Core + 26 App methods, plus 10 unchanged original location methods.
The Core source, Core fixture, eight protected originals, register and all
R1 source/evidence remain unchanged. Swift, App, native reveal, mounted
SwiftUI, keyboard, VoiceOver, RTL and device acceptance remain NOT_RUN.
