# SynchronizedDictionary outgoing lifetime

The original setter, removeValue and removeAll can discard generic stored state while holding their NSLock. Deinitialization of that state can call back into the same original dictionary. This source change retains the exact stored key/value pair, or the native dictionary buffer for removeAll, through the existing unlock. It then ends the retained lifetime with withExtendedLifetime.

The original mutation statements, public API, NSLock, stored-key identity, getters/snapshots and explicit callback-under-lock semantics are preserved. There is no recursive lock, replacement collection or producer seam. Hashable hashing/equality and dictionary(using:) remain under their original lock.

Ten identical original-type fixtures cover value and stored-key release, distinct equal lookup keys, ordinary native Dictionary key identity, real snapshot lifetime, and bounded actual concurrent operations. Their deinit callback schedules a genuine original getter and records whether it completes before deinit finishes. Actual reader entry, reader/group completion and queue barriers are observed; all evidence uses keepAlways attachments. A timeout records failure and retains unresolved work; no forced unlock or cleanup converts it to success.

Source is allocated by Root dede7 and claimed in Asana1221239471170744 before implementation. Baseline/candidate native outcomes are NOT_RUN. Ten original consumers were found in qualifiedCDD, but no current application reentrant destructor or application deadlock is claimed. The full original package/dependency route and finite runtime require a separate grant. Engine remains combined source64MiB/256MiB, Native0.
