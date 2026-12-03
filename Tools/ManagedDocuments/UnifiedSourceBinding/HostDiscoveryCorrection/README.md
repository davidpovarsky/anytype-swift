# Public Host discovery correction

The selected original native source is now
061dde6aa875bd275e1f45ce0763bee6de0d59b1. It supersedes the pre-production
bf7729c1bf10a39371f8faad84ff11604eb216f5 candidate before any successor
Apple native artifact was produced.

The actual public Host source contract first reads GET /v1/pinkha/capabilities.
The earlier candidate advertised four source fields only on the separate bound
workspace capability route. The new source exposes the same versions on both
existing routes; it changes no authentication, token, account, run or Space rule.

One new actual original mobile HTTP case passed after native authentication:
the public Host discovery endpoint, the bound workspace response, its current
account/run headers and four version fields agree. The test ran0.25s, exit0;
its exact command, source, log and receipt are archived here. No earlier source,
asset, peer or Swift acceptance cohort was replayed.

The previous SourceV1Candidate packet and its raw receipts remain intact.
Apply its d527-to-bf source patch, then this exact bf-to-061 incremental patch,
or consume the original immutable061 source directly. The new versioned native
freeze lists47 exact changed files and15 individually scoped native cohorts.
It preserves prior partial/failure evidence and never relabels every historical
gate as a run on the final freeze.

A new source-v1 Apple artifact and real public Swift/native round trip are
still separate pending gates. Older d527 binaries cannot supply source-v1.
This correction activates no consuming application, real-user migration,
release branch or original-renderer UI claim.
