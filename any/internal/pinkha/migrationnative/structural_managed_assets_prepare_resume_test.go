package migrationnative

import (
	"bytes"
	"encoding/json"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

// This new selector checks native recovery of one exact caller-owned input.
// Not calling Prepare models delivery loss before native reservation; discarding
// its first response models an acknowledgement loss. The first response is kept
// only as the test oracle and is never supplied to native recovery. This is not
// a Swift-journal or HTTP transport qualification. The existing separately
// passed current-owner guard selector retains the actual revoked-writer proof.
func TestStructuralManagedAssetsActualANYStorePrepareResumeNeverDelivered(t *testing.T) {
	for _, authority := range []string{"creation-v2", "source-v1"} {
		t.Run(authority, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if authority == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			f.epochInput = managedStructuralStoreSeed(t, f, "asset-resume-"+authority)
			_, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			before := torahStoreRead(t, f)
			beforeShared := torahStoreSharedRead(t, before)
			data := []byte("exact never-delivered attachment \x00 e\u0301 שלום 🌱")
			capture := space.StructuralManagedAssetAppendCapture{
				Contract: space.StructuralManagedAssetAppendContract, ObjectID: f.objectID,
				EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest("asset-resume-primary-" + authority),
				ExpectedProjectionSHA256: before.Editor.ProjectionSHA256, ExpectedNativeParents: before.Editor.NativeFrontier,
				Upload: space.ManagedAssetUpload{MutationID: "fa8b4392-6d2c-4ecb-9eea-3841b973f885", Name: "resume.bin",
					Mime: "application/octet-stream", Size: int64(len(data)), SHA256: structuralStoreDigest(string(data)),
					Consent: true, IfVersion: before.Editor.ProjectionSHA256},
			}
			service := managedAssetStoreService(t, f)
			proposal, err := service.CaptureStructuralManagedAsset(f.ctx, capture)
			require.NoError(t, err)
			frozenInput, err := json.Marshal(proposal.Input)
			require.NoError(t, err)
			frozenData := bytes.Clone(data)
			// This second operation is captured now and never prepared. It will
			// later retain this exact ID/CAS after another legitimate append.
			staleCapture := capture
			staleCapture.OperationID = structuralStoreDigest("asset-resume-stale-unreserved-" + authority)
			staleCapture.Upload.MutationID = "728a387c-3fc7-4d82-bd2c-cae6931cb51a"
			staleProposal, err := service.CaptureStructuralManagedAsset(f.ctx, staleCapture)
			require.NoError(t, err)
			frozenStale, err := json.Marshal(staleProposal.Input)
			require.NoError(t, err)

			// A delivered native status reports its existing error, not a new
			// structured absent state and not a generic-error inference.
			absent, err := service.StructuralManagedAssetStatus(f.ctx, proposal.Input)
			require.Nil(t, absent)
			require.EqualError(t, err, "migration intent: preparation not found")
			require.Equal(t, beforeShared, torahStoreSharedRead(t, torahStoreRead(t, f)))
			first, err := service.PrepareStructuralManagedAsset(f.ctx, proposal.Input, data)
			require.NoError(t, err)
			require.NotNil(t, first)
			require.Equal(t, "prepared", first.State)
			require.False(t, first.NativeRecordObserved)
			require.False(t, first.EditorReferenceCreated)
			require.NotEmpty(t, first.Record.AssetRecord.ChangeID)
			require.NotEmpty(t, first.Record.AssetRecord.RawSHA256)
			require.NotEmpty(t, first.Record.AssetRecord.PayloadSHA256)
			require.Equal(t, beforeShared, torahStoreSharedRead(t, torahStoreRead(t, f)))

			// The native first envelope survives a real Store close/reopen.
			// Recovery receives only the frozen caller input and original bytes.
			f.close()
			f.open()
			service = managedAssetStoreService(t, f)
			var same space.StructuralManagedAssetAppendInput
			require.NoError(t, json.Unmarshal(frozenInput, &same))
			status, err := service.StructuralManagedAssetStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, "prepared", status.State)
			require.Equal(t, first.Record, status.Record)
			require.False(t, status.NativeRecordObserved)
			resumed, err := service.PrepareStructuralManagedAsset(f.ctx, same, frozenData)
			require.NoError(t, err)
			require.Equal(t, "prepared", resumed.State)
			require.Equal(t, first.Record, resumed.Record)
			require.False(t, resumed.NativeRecordObserved)
			require.False(t, resumed.EditorReferenceCreated)
			require.Equal(t, beforeShared, torahStoreSharedRead(t, torahStoreRead(t, f)), "status and exact prepare replay must append nothing")
			unchangedInput, err := json.Marshal(same)
			require.NoError(t, err)
			require.Equal(t, frozenInput, unchangedInput)
			require.Equal(t, data, frozenData)

			// One separate, explicit commit advances the frontier. It is never
			// part of prepare-resume. The stale operation keeps its captured CAS.
			stored, err := service.CommitStructuralManagedAsset(f.ctx, same)
			require.NoError(t, err)
			require.True(t, stored.NativeRecordObserved)
			require.Equal(t, first.Record, stored.Record)
			afterStored := torahStoreSharedRead(t, torahStoreRead(t, f))
			var staleSame space.StructuralManagedAssetAppendInput
			require.NoError(t, json.Unmarshal(frozenStale, &staleSame))
			absent, err = service.StructuralManagedAssetStatus(f.ctx, staleSame)
			require.Nil(t, absent)
			require.EqualError(t, err, "migration intent: preparation not found")
			staleResult, err := service.PrepareStructuralManagedAsset(f.ctx, staleSame, frozenData)
			require.Error(t, err, "an absent reservation must not refresh the original stale CAS")
			require.Nil(t, staleResult)
			absent, err = service.StructuralManagedAssetStatus(f.ctx, staleSame)
			require.Nil(t, absent)
			require.EqualError(t, err, "migration intent: preparation not found", "stale refusal created no reservation")
			unchangedStale, err := json.Marshal(staleSame)
			require.NoError(t, err)
			require.Equal(t, frozenStale, unchangedStale)
			require.Equal(t, afterStored, torahStoreSharedRead(t, torahStoreRead(t, f)))

			// Exact prepare replay also returns a previously stored first record
			// before attempting reconstruction against the advanced projection.
			replayed, err := service.PrepareStructuralManagedAsset(f.ctx, same, frozenData)
			require.NoError(t, err)
			require.Equal(t, "stored-awaiting-current-read", replayed.State)
			require.True(t, replayed.NativeRecordObserved)
			require.Equal(t, first.Record, replayed.Record)
			require.Equal(t, afterStored, torahStoreSharedRead(t, torahStoreRead(t, f)))
			f.close()
		})
	}
}
