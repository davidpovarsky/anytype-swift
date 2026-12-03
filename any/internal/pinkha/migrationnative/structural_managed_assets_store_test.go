package migrationnative

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"testing"
)

func managedAssetStoreService(t *testing.T, f *structuralEditorStoreFixture) space.StructuralManagedAssetsService {
	t.Helper()
	s, ok := f.sp.Objects().(space.StructuralManagedAssetsService)
	require.True(t, ok)
	return s
}
func managedAssetReferenceCapture(t *testing.T, f *structuralEditorStoreFixture, label string, op space.StructuralManagedAssetReferenceOperation) *space.StructuralManagedAssetReferenceProposal {
	t.Helper()
	r := torahStoreRead(t, f).Editor
	p, err := managedAssetStoreService(t, f).CaptureStructuralManagedAssetReference(f.ctx, space.StructuralManagedAssetReferenceCapture{Contract: space.StructuralManagedAssetReferenceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest(label), ExpectedProjectionSHA256: r.ProjectionSHA256, ExpectedNativeParents: r.NativeFrontier, Operation: op})
	require.NoError(t, err)
	return p
}
func managedAssetReferenceCommit(t *testing.T, f *structuralEditorStoreFixture, in space.StructuralManagedAssetReferenceInput) *space.StructuralEditorGroupReceipt {
	t.Helper()
	s := managedAssetStoreService(t, f)
	p, err := s.PrepareStructuralManagedAssetReference(f.ctx, in)
	require.NoError(t, err)
	require.False(t, p.Record.NativeRecordObserved)
	v, err := s.CommitStructuralManagedAssetReference(f.ctx, in)
	require.NoError(t, err)
	require.Equal(t, p.Record.ChangeID, v.Record.ChangeID)
	require.True(t, v.Record.NativeRecordObserved)
	require.False(t, v.Record.ProjectionQualified)
	return v.Record
}
func TestStructuralManagedAssetsActualANYStoreAppendReference(t *testing.T) {
	for _, authority := range []string{"creation-v2", "source-v1"} {
		t.Run(authority, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if authority == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			f.epochInput = managedStructuralStoreSeed(t, f, "asset-"+authority)
			_, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			before := torahStoreRead(t, f)
			data := []byte("native asset e\u0301 שלום 🌱")
			capture := space.StructuralManagedAssetAppendCapture{Contract: space.StructuralManagedAssetAppendContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest("asset-append-" + authority), ExpectedProjectionSHA256: before.Editor.ProjectionSHA256, ExpectedNativeParents: before.Editor.NativeFrontier, Upload: space.ManagedAssetUpload{MutationID: "4d2a229b-e6a6-4c3a-99de-18ee98f06cba", Name: "attachment.bin", Mime: "application/octet-stream", Size: int64(len(data)), SHA256: structuralStoreDigest(string(data)), Consent: true, IfVersion: before.Editor.ProjectionSHA256}}
			s := managedAssetStoreService(t, f)
			proposal, err := s.CaptureStructuralManagedAsset(f.ctx, capture)
			require.NoError(t, err)
			require.True(t, proposal.CurrentStoreWriterCheckedAtCapture)
			require.False(t, proposal.SignedEnvelopeAdmissionEstablished)
			prepared, err := s.PrepareStructuralManagedAsset(f.ctx, proposal.Input, data)
			require.NoError(t, err)
			require.Equal(t, "prepared", prepared.State)
			require.False(t, prepared.NativeRecordObserved)
			require.False(t, prepared.EditorReferenceCreated)
			require.True(t, prepared.Record.Preflight.FutureHistoryWithinBound)
			require.True(t, prepared.Record.Preflight.JournalEntryWithinBound)
			require.LessOrEqual(t, prepared.Record.Preflight.SignedEnvelopeBytes, 1<<20)
			require.Equal(t, before.Editor.Blocks, torahStoreRead(t, f).Editor.Blocks)
			staleCapture := capture
			staleCapture.OperationID = structuralStoreDigest("asset-stale-" + authority)
			staleCapture.Upload.MutationID = "ef7f7fc8-77c9-4f31-98da-03768915870b"
			staleProposal, err := s.CaptureStructuralManagedAsset(f.ctx, staleCapture)
			require.NoError(t, err)
			stalePrepared, err := s.PrepareStructuralManagedAsset(f.ctx, staleProposal.Input, data)
			require.NoError(t, err)
			frozen, err := json.Marshal(proposal.Input)
			require.NoError(t, err)
			f.close()
			f.open()
			s = managedAssetStoreService(t, f)
			var same space.StructuralManagedAssetAppendInput
			require.NoError(t, json.Unmarshal(frozen, &same))
			status, err := s.StructuralManagedAssetStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, prepared.Record, status.Record)
			stored, err := s.CommitStructuralManagedAsset(f.ctx, same)
			require.NoError(t, err)
			require.True(t, stored.NativeRecordObserved)
			require.True(t, stored.AssetContentReadbackVerified)
			require.Equal(t, prepared.Record, stored.Record)
			require.False(t, stored.EditorReferenceCreated)
			require.False(t, stored.CurrentWriterLeaseGranted)
			staleResult, staleErr := s.CommitStructuralManagedAsset(f.ctx, staleProposal.Input)
			require.Error(t, staleErr)
			require.NotNil(t, staleResult)
			require.Equal(t, "obsolete", staleResult.State)
			require.False(t, staleResult.NativeRecordObserved)
			require.Equal(t, stalePrepared.Record, staleResult.Record)
			current := torahStoreRead(t, f)
			require.Equal(t, before.Editor.Blocks, current.Editor.Blocks)
			require.Equal(t, before.Effects, current.Effects)
			legacy, ok := f.sp.(space.ManagedDocumentAssets)
			require.True(t, ok)
			ref, content, err := legacy.ReadManagedAsset(f.ctx, f.objectID, stored.Record.AssetRecord.Asset.FileID)
			require.NoError(t, err)
			require.Equal(t, data, content)
			require.Equal(t, stored.Record.AssetRecord.Asset.SHA256, ref.SHA256)
			other := capture.Upload
			other.MutationID = "04e1006e-8bbb-4d93-a09c-7792b2a1e031"
			_, err = legacy.AttachManagedAsset(f.ctx, f.objectID, other, data, nil)
			require.Error(t, err, "old attach does not admit a fresh structural asset")
			forged := stored.Record.AssetRecord
			forged.RawSHA256 = structuralStoreDigest("forged")
			_, err = s.CaptureStructuralManagedAssetReference(f.ctx, space.StructuralManagedAssetReferenceCapture{Contract: space.StructuralManagedAssetReferenceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest("forged-" + authority), ExpectedProjectionSHA256: current.Editor.ProjectionSHA256, ExpectedNativeParents: current.Editor.NativeFrontier, Operation: space.StructuralManagedAssetReferenceOperation{Kind: "insert-reference", Insert: &space.StructuralManagedAssetReferenceInsert{TargetID: f.blockID, Placement: "after", AssetRecord: forged, Presentation: "file"}}})
			require.Error(t, err)
			insert := managedAssetReferenceCapture(t, f, "asset-reference-"+authority, space.StructuralManagedAssetReferenceOperation{Kind: "insert-reference", Insert: &space.StructuralManagedAssetReferenceInsert{TargetID: f.blockID, Placement: "after", AssetRecord: stored.Record.AssetRecord, Presentation: "file"}})
			require.NotNil(t, insert.FocusBirth)
			require.Equal(t, 0, *insert.FocusBirth)
			added := managedAssetReferenceCommit(t, f, insert.Input)
			require.Len(t, added.NativeRecordIDs, 2)
			id := added.NativeRecordIDs[1]
			readInput := space.StructuralManagedAssetReferenceReadRequest{Contract: space.StructuralManagedAssetReferenceReadContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID}
			read, err := s.ReadStructuralManagedAssetReferences(f.ctx, readInput)
			require.NoError(t, err)
			require.Len(t, read.References, len(read.Window.Editor.Blocks))
			matched := 0
			for i, r := range read.References {
				require.Equal(t, read.Window.Editor.Blocks[i].ID, r.BlockID)
				if r.BlockID == id {
					matched++
					require.True(t, r.Supported)
					require.Equal(t, stored.Record.AssetRecord, r.Reference.AssetRecord)
				} else {
					require.False(t, r.Supported)
					require.Nil(t, r.Reference)
				}
			}
			require.Equal(t, 1, matched)
			canonical := bytes.Clone(torahStoreBlock(t, read.Window.Editor, id).CanonicalContent)
			move := managedAssetReferenceCapture(t, f, "asset-move-"+authority, space.StructuralManagedAssetReferenceOperation{Kind: "move-reference", Move: &space.StructuralManagedAssetReferenceMove{BlockID: id, TargetID: f.blockID, Placement: "before"}})
			managedAssetReferenceCommit(t, f, move.Input)
			read, err = s.ReadStructuralManagedAssetReferences(f.ctx, readInput)
			require.NoError(t, err)
			moved := torahStoreBlock(t, read.Window.Editor, id)
			richStoreUnchangedExcept(t, canonical, moved.CanonicalContent, "nav")
			for _, r := range read.References {
				if r.BlockID == id {
					require.True(t, r.Supported, "a historical exact asset in a newer closure stays valid")
				}
			}
			afterReference := torahStoreSharedRead(t, torahStoreRead(t, f))
			replay, err := s.CommitStructuralManagedAsset(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, stored.Record, replay.Record)
			require.Equal(t, afterReference, torahStoreSharedRead(t, torahStoreRead(t, f)))
			changed := same
			changed.Upload.Name = "changed.bin"
			_, err = s.StructuralManagedAssetStatus(f.ctx, changed)
			require.Error(t, err)
			// Old rich and complete routes cannot adopt this reference's operation ID.
			_, err = richStoreService(t, f).StructuralEditorRichGroupStatus(f.ctx, space.StructuralEditorRichGroupInput{Contract: space.StructuralEditorCompleteRichContract, Input: insert.Input.Input, Operation: space.StructuralEditorRichOperation{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: id}}})
			require.Error(t, err)
			remove := managedAssetReferenceCapture(t, f, "asset-remove-"+authority, space.StructuralManagedAssetReferenceOperation{Kind: "remove-reference", Remove: &space.StructuralManagedAssetReferenceRemove{BlockID: id}})
			managedAssetReferenceCommit(t, f, remove.Input)
			final := torahStoreRead(t, f)
			require.Equal(t, before.Editor.Blocks, final.Editor.Blocks)
			require.Equal(t, before.Effects, final.Effects)
			_, content, err = legacy.ReadManagedAsset(f.ctx, f.objectID, ref.FileID)
			require.NoError(t, err)
			require.Equal(t, data, content, "remove-reference never deletes original asset bytes")
			f.close()
			f.open()
			s = managedAssetStoreService(t, f)
			recovered, err := s.StructuralManagedAssetStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, stored.Record, recovered.Record)
			require.True(t, recovered.NativeRecordObserved)
			recoveredReference, err := s.StructuralManagedAssetReferenceStatus(f.ctx, insert.Input)
			require.NoError(t, err)
			require.Equal(t, added.ChangeID, recoveredReference.Record.ChangeID)
			require.True(t, recoveredReference.Record.NativeRecordObserved)
			f.close()
		})
	}
}
