# PRO-02 qualified native source delta

This exact Git diff extends the original native aggregate at `fe2c7b8f8260df70af170dd1842938dda761e444` to `d5279d963e2ae43d554956981fd7e484e19bdfe4`. It adds authenticated signed Unified Documents operations and their native acceptance without a new engine or document store.

The aggregate has no Git remote. `source.patch` is the publishable reproducible delta; `source.json` pins every old/new file hash, the retained Git bundle and component test receipts. Materialize and verify the existing original-source fe2 profile first, verify all before hashes (new files must be absent), apply the patch in an isolated checkout, then verify all after hashes. Do not apply it to a differently pinned upstream or an active build directory. The original-source Apple successor controller produces the complete closure and its own binary/ABI receipts.

New native HTTP lifecycle, strict JSON and exact Unicode fingerprint tests passed. The five preexisting block CAS tests passed on the changed optional TraceIds plumbing and are reused; their combined early command also contains a later failing new-fixture test, which is retained rather than relabeled successful. See the qualification object for the exact receipts.

The native adapter protocol is documented in the resulting `any/docs/unified-documents-managed-v1.md`. ACK is a verified historical local commit, not remote sync/backup completion. No production merge, real-user migration or three-app acceptance is implied by this source publication.
