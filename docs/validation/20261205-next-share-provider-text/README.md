# Original Share preservation: genuine Catalyst acceptance
Conversation: conv-255b921ab603498188a57fe1ea49dfdb
Task: 1221195927519406
Source: cf921df75cf3fad710ffb80a4518d6b1f087e43f

R9, job_eb0b77c2825c, finished 2026-12-05T23:23:25Z: native exit0,19/19PASS,0skips. Entire original SharedContentManager package with original AnytypeCore/Logger/AppTarget and pinned Pulse/SwiftProtobuf/swift-log, actual Mac Catalyst arm64 destination, Xcode27.0, original package platforms unchanged. All77 source inputs were byte-identical before/after.

The original17 test methods and assertions are byte-identical to ca5c after removing only the new Darwin import; fixture creation uses filesystem realpath to avoid Foundation's /var abbreviation. Two new exact Unicode/UTF8/UTF16 cases retain every Unicode scalar and UTF8 byte. The single native provider request preserves legacy NSString and decodes advertised data with Apple's original NSString NSItemProviderReading factory.

Acceptance covers original package behavior: all extension items, exact file copies,32colliding names,16concurrent file providers, owned cache cleanup, cancellation after original callback, stale producer conflict, exact payload acknowledgement, two manager instances, and retention of newer/other files. These are not actual separate extension processes or mounted iPhone/iPad UI tests. Original Share extension and two App consumer callsites remain grammar-only; whole App/SDK/device/TestFlight are not certified by this gate. Prompt cancellation before a provider returns is separate work.

Failures remain explicit: R1 simulator infrastructure exit73; R4 native17=11PASS6FAIL; R6 compile exit65/0run; R7 native19=12PASS7FAIL; R8 native19=16PASS3CRASH. R5 one operational observation passed and is not counted as product acceptance. R9 repairs those diagnosed native failures with unchanged strict assertions.

The immutable produced Apple Debug-maccatalyst cohort and raw xcresult remain on Mac1. The JSON inventory does not replace an Apple xctestrun manifest or authorize replay against a different source/toolchain.
