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

## Native qualification at the unchanged implementation source

Implementation commit: `048b2f8d23c555dd25fbb1e463e7984985e459d3` (tree `2a4667655a6f37043c31bca28e6f0f5a368afd04`). This qualification changes documentation only. The source-only cutoff above is retained as history.

On 2026-12-04, the original full PinkhaKit package completed the seven new `PinkhaSourceComparisonInsertionTests` methods with **7 PASS / 0 failures**. Native execution ran from **19:52:33.916457 UTC** to **19:53:23.502704 UTC**; the complete native and syntax job terminated at **19:53:23.808559 UTC**, exit 0. Apple Swift 6.4.2 on arm64 macOS 27 used one build job, the lane's existing isolated cache, and the unchanged original TorahInspectorCore dependency `fc4b0aca347e6ad9f9172231b3f06d0fba184fea`.

All **222 input entries** were unchanged before and after execution. The original dependency and tracked consumer source were clean. Only the seven new methods were selected; previously accepted suites were not replayed. Fresh measured capacity and ownership admission was recorded before launch; no competing team compiler was active.

All three exact App consumer files passed `swiftc -frontend -parse`, exit 0. These are syntax checks, not App typechecking or mounted product acceptance.

| Evidence | SHA256 |
| --- | --- |
| Native result | `5b12ea4f27a1d3bd0c99a4ed5c5198dd8d41fa0f6d425825face39734cbc7789` |
| Input manifest (222 entries) | `3500ef5021bbacc73b09c5893acb275097d8eaac0f93b750072f60884cdb1e7b` |
| Native log | `c0416964853ce17025736a2ed3dfdbe3583ae43422a33dfdd88b1dba21df4f21` |
| Exact App3 syntax result | `d630087fab207ce2b963c06f5d90d61df7c731a3e72f800c50bc34b70cf026f5` |
| Executed runner | `82561a91a65a6b0fb6ac260900a09462b9bc224f9f9eb0904588e57f8a2d5819` |
| Fresh admission | `40d77f448054e9c476cb32b8abc4a433f81b314ea96a1417060430e76f0fbf3c` |
| Closed bundle (18,800 bytes; 10 regular members) | `7b987d31726fb91ae7c3b2b66465f2dda76cb2b8f80b7e4fde9063bac6185cf0` |
| Closed bundle manifest (9 indexed entries) | `9369829411d145fb817e8eefc0e6947fb7ba9829d09178a2f133777fbd3bca40` |
| Independent two-host verification | `9cf7298c36e0a32a827d3b20c916a33de605c294ce84f1ba52a59edd6267e8aa` |

Private evidence is preserved independently on the Mac build host and development-server. The transferred bytes and every indexed member were verified, then independently read back on development-server at 20:00 UTC. No new archive upload was attempted after the previously observed shared archive quota failure.

| Exact tested source | SHA256 |
| --- | --- |
| `PinkhaSourceComparisonView.swift` | `24cf3f817781d97d71efb554b500f6028a0b5da51abb23638769bd1e5ee66a1e` |
| `PinkhaResearchWorkspaceView.swift` | `8690cb463295b3988159ffbd969e49238e467eeecba24eaee5e47ff01d83068e` |
| `PinkhaResearchWorkspaceModel.swift` | `234ccc28e938d7d0f85cb62fcbaffb76348acf37a7d089679f73d8f1b3c4180e` |
| `PinkhaSourceComparisonInsertion.swift` | `f4298b3a6fcc6e25d0607f81ca8148cd17221d88b65ee3c889dfcac809924f00` |
| `PinkhaSourceComparisonInsertionTests.swift` | `878127999919bd3ae866c9995be22bb2b1bc0df29b7ea6285f0547c4a9d62f10` |

An independent source review found the exact immutable request, synchronous admission, original transfer/receipt callback, fresh repository revalidation, busy presentation guards and retained authority boundaries clear. That review did not execute native operations.

**Remaining acceptance:** actual mounted insertion, original receipt/block/association readback, Undo, owner and permission changes, drag/drop, focus, VoiceOver, iPhone/iPad, whole-App typechecking and release gates. These remain open with their original owners. Component success does not establish those outcomes.
