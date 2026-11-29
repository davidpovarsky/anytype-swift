# Nonblocking cooperative-cancellation regression

This source-only successor changes the test handshake in `admittedOperationIsCancelledCooperatively`. Its three barriers use checked continuations and suspend the async caller. Each retains the original five-second Dispatch deadline. Admission, explicit release, cancellation observation, late-completion refusal and both task joins remain mandatory.

The production helper remains exactly `38360897fff22c11cc36efc91ae5eaf5279fe8fa` (3,606 bytes). The corrected fixture is `5728a42e18e80d418443f2a04acca8ee7327e3c2` (19,730 bytes). The complete two-source compilation input is **23,336 bytes**. The other seven case bodies, eight names and eight concurrent-race iterations are unchanged.

## Original result and source scope

The genuine earlier Oracle attempt compiled successfully and produced seven PASS rows plus one FAIL at the operation-admission assertion. Its complete run log is `205830065f6ffe28140b40164ba1eba933b3888e`, 857 bytes, SHA256 `14501203d1696b0a33a181e2b8cb7e9d96d55564d4bfeda3faf5192da92157c9`. N has now whole-read that log and the original job, stdout, retained primary and bounded retrieval envelope. The source contract records the earlier moment when that log had not yet been created remotely; that historical statement remains intact.

The original aggregate outcome stays **FAIL**. This corrected fixture has not been compiled or run at source freeze. Root owns its fresh bounded compiler/runtime admission and complete result retention. The shared production state machine is unchanged; this fixture correction does not diagnose the old T2-L relaunch failure or establish native Account.Select, account storage, cloud, app or device acceptance.

## Exact preservation

The two-block inverse restores the complete prior fixture. Six existing assertion lines and the caller/release/worker joins are byte-identical. All prior production, generated source, exception-register entries, source contracts and results remain reachable and unchanged. Only the one test path changes outside this fresh evidence directory.

The helper has one locked terminal outcome. Early open is latched; only one of open or deadline may resume its waiter. Callback/resumption occurs after unlocking. Task cancellation never opens the release barrier. An external finite runtime owner is still required for task joins and scheduler failure; this source does not promise exhaustive interleavings or forced interruption of admitted work.

## Review and rollback

Use `SOURCE-CONTRACT.json`, `SOURCE-INVERSE.json` and the separate independent peer for the finite source scope. `test-recipe.json` preserves the exact two-source flags and eight required outputs. The small extracted helper is reference evidence only, not a third compilation input.

Rollback restores only the predecessor test blob `86e51c8434209bcd241cd5d1d6fecd4abc4daa68`. Keep production383608 and every original outcome/evidence file. No prior runtime directory is reused or altered by this publication.
