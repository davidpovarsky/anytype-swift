# Comparison to original document: collected excerpt transfer

Asana child: `1221182204975142` (IDEA09).
Coherent isolated base: `d2867c9d59e4cc4d1419dde8c79045f837ccbd46`, an ordinary merge of shared `f927cb9870707178d88fb5befd8bc57bfff8db6b` and qualified comparison leaf `52097b012078f140464aff372852bbdf8f1af050`. Current basket ordering and all earlier comparison source remain present.

## User behavior

Each qualified collected excerpt in the comparison gains an explicit Insert collected excerpt into document action and a drag affordance using the original transfer item provider. The action transfers the complete original collected excerpt. It does not convert a text selection or extract new text from a fetched or link-only source. Such sources retain the original Open segment route.

The insertion button uses the current original editing capability. Admission is synchronous, before the Task starts. Source choice, Close and source-opening actions are disabled and guarded only while insertion is in flight; interactive dismissal is also disabled then. After the original insertion callback acknowledges, the comparison closes. An actual failure stays visible, preserves the attempted request and permits closing to inspect the document. The presentation does not offer or perform an automatic or blind write retry.

A drag is only an explicit original transfer intent. Its destination retains responsibility for original permissions, insertion and acknowledgement; creating an item provider is not reported as a successful write.

## Exact request and authority

The request captures the original capture UUID and the unchanged result of PinkhaCollectedSource.transferForInsertion(). A sorted Codable-byte witness contains every original transfer field, including exact Unicode, retained provider payload, source context and retrieval timestamp. The witness is checked at explicit action/dispatch, not during scrolling. Display grouping is not transferred source identity.

The View revalidates the current original pane/document/capture before dispatch. An additive WorkspaceModel acknowledgement method reads the current collection through the original repository inside the unchanged save/mutation envelope, refuses missing/ambiguous or changed captures, rechecks cancellation and current editing capability, then invokes the existing insertSource callback. That callback already validates the actual owner and uses PinkhaSourceInsertionReceipt.insert. Only that original receipt path establishes success; a global error field does not.

No original transfer permission, source model, provider, repository, metadata/CAS implementation, native owner or insertion producer is changed. No fetched text is retained, license inferred, source normalized, duplicate store created or alternative writer introduced. A post-dispatch Task cancellation cannot relabel an acknowledgement returned by the supplied original operation as a retry. Retirement fences UI publication only; it does not replace the original owner's write lifetime.

## Source preservation

Exactly three existing consumer files change, plus one new Core request/presentation helper and one new focused test file. Removing the additive WorkspaceModel method reconstructs its original complete bytes. Reverting the sole Workspace View callback argument change reconstructs its complete original bytes. The Comparison View's existing loadLeft/loadRight/open suffix remains byte-identical. Original Core Models, Repository, Pane, Coordinator and native insertion receipt are unchanged.

Existing original edition fixtures and accepted test files are unchanged. New request tests reuse the actual retained original fixture; modified-field negative controls are explicitly synthetic and are not provider observations.

## Qualification cutoff

Source implementation only: **seven new native methods NOT_RUN; three App grammar parses NOT_RUN**.

Prepared new cases cover exact retained payload/capture preservation; every transfer field including timestamp and canonical-equivalent Unicode changes; refusal of link-only and unqualified legacy captures; synchronous single admission and duplicate dispatch; cancellation before dispatch; original acknowledgement after post-dispatch cancellation; and uncertain failure/retirement without retries or late UI publication.

Controlled async continuations exercise this genuinely used transient state only. They are not fake native owners, native insertion receipts or mounted App acceptance. Actual insertion, native block/association readback, Undo, owner/permission changes, drag/drop, focus, VoiceOver, iPhone/iPad and release acceptance remain open with their original owners.
