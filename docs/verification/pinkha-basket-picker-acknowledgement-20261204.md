# Basket picker save acknowledgement

## Source and behavior

Source: `f73f4e82ea75adda8cb6dd54630c6a9bb2e3ceb3`

Base: `1952da1373d15b33006c2b55eef3cc1a3eb10e75`

Branch: `codex/pinkha-pro02-basket-picker-20261204`

The collection picker previously awaited a nonthrowing wrapper and inferred success from the shared workspace error. An unrelated reload could clear or replace that error, so it was not a durable save acknowledgement. The picker also allowed dismissal during the original mutation.

The existing `collect(_ item: TorahAssociationItem)` now forwards its result through the existing throwing `save` path. Its retention and repository operation are unchanged. The picker latches its local operation state synchronously before scheduling the asynchronous work, keeps failures local, and closes only when the original save returns successfully. It does not discard a received acknowledgement after a later cancelled refresh. Its Close action and interactive dismissal are disabled only during this picker operation, and the source-choice controls prevent a second dispatch.

The original repository, canonical identity, retention policy, metadata store, native owner and mutation/read functions were not changed. The model diff contains only the documented overload signature and forwarding change. Its unchanged native save/mutate/read suffix has SHA256 `652f1e1ded18dbdee4aa111421a1ac944d4099377dc72822a2ee4ac8d8472159`. The separate transfer overload already uses the original throwing save and remains byte-identical.

## Exact native syntax receipt

On 2026-12-04 at 15:52:49 UTC, both actual changed App files from a clean Git checkout of the published source were parsed by the native Swift compiler. Exit status was 0, the output log was empty, both input hashes remained unchanged and the source checkout remained clean.

| File | SHA256 |
| --- | --- |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceView.swift | `11e0823419b5c2bffd99f1d8e8681716b9231e67d4c203f8ca932f6eabf545f5` |
| Anytype/Sources/Pinkha/Authoring/Research/PinkhaResearchWorkspaceModel.swift | `d76168e9b16a0b00111dd344475a4fe943395f793efb0a63d94da648a9aa2f32` |

The private syntax receipt has SHA256 `6e274063794f452975a00e8b7e34866300feccc47e87df7ff3dd9123126b1198`. The two-member evidence bundle is 899 bytes, SHA256 `b7716a28f7e6d5e991fec41410495f3aaddc1d420052cc76daf01c968b35271e`, verified on the Apple runner and development server. The empty syntax log has SHA256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.

This is syntax and source qualification only. No replacement native-owner test seam was invented, and no previously accepted repository test was replayed. Full App typechecking, mounted UI, actual mutation acknowledgement, permissions, retention and cold-reopen acceptance remain open with their original owners. This leaf does not close IDEA01.
