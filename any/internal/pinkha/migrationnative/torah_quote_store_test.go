package migrationnative

import (
	"bytes"
	"encoding/json"
	"testing"
	"unicode/utf16"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

// This cohort uses the existing real ANY SDK catalog, signed native tree,
// Store and private structural journal. The new source carrier is opaque DATA;
// these synthetic bytes do not assert an external provider/annotation identity.
func torahStoreService(t *testing.T, f *structuralEditorStoreFixture) space.TorahQuoteInsertionService {
	t.Helper()
	service, ok := f.sp.Objects().(space.TorahQuoteInsertionService)
	require.True(t, ok, "the exact native candidate must expose its optional quote interface")
	return service
}

func torahStoreRead(t *testing.T, f *structuralEditorStoreFixture) *space.TorahQuoteAssociationRead {
	t.Helper()
	value, err := torahStoreService(t, f).ReadTorahQuoteInsertions(f.ctx, space.TorahQuoteInsertionReadRequest{
		Contract: space.TorahQuoteInsertionContract, ObjectID: f.objectID,
	})
	require.NoError(t, err)
	require.NotNil(t, value)
	require.Equal(t, space.TorahQuoteInsertionContract, value.Contract)
	require.True(t, value.CompleteOperationClosureVerified)
	require.NotNil(t, value.Editor)
	read := value.Editor
	require.Equal(t, space.StructuralEditorServiceContract, read.Contract)
	require.Equal(t, space.TorahQuoteEditorGrammar, read.Grammar)
	require.Equal(t, f.spaceID, read.SpaceID)
	require.Equal(t, f.objectID, read.ObjectID)
	require.Equal(t, f.epoch.ChangeID, read.EpochCID)
	require.Equal(t, f.epoch.SeedActivationCID, read.SeedActivationCID)
	require.Equal(t, f.epoch.SeedSHA256, read.SeedSHA256)
	require.True(t, read.CurrentSignedFrontierVerified)
	require.True(t, read.WholeGroupSemanticsVerified)
	require.True(t, read.AtomicallyPublished)
	require.True(t, read.Provisional)
	require.False(t, read.CurrentWriterLeaseGranted)
	return value
}

func torahStoreBlock(t *testing.T, read *space.StructuralEditorRead, id string) space.StructuralEditorBlock {
	t.Helper()
	var result space.StructuralEditorBlock
	found := 0
	for _, block := range read.Blocks {
		if block.ID == id {
			result = block
			found++
		}
	}
	require.Equal(t, 1, found, "the complete rooted materializer must contain exactly one target")
	return result
}

func torahStoreCapture(t *testing.T, f *structuralEditorStoreFixture, read *space.StructuralEditorRead,
	label string, placement space.TorahQuotePlacement, direction space.TorahQuoteDirection,
	encoding space.TorahQuoteSourceEncoding) space.TorahQuoteInsertionCapture {
	t.Helper()
	selected := torahStoreBlock(t, read, f.blockID)
	request := space.TorahQuoteInsertionCapture{
		Contract: space.TorahQuoteInsertionContract, ObjectID: f.objectID, EpochCID: read.EpochCID,
		OperationID: structuralStoreDigest(label), ExpectedSeedActivationCID: read.SeedActivationCID,
		ExpectedSeedSHA256: read.SeedSHA256, ExpectedProjectionSHA256: read.ProjectionSHA256,
		ExpectedNativeParents: append([]string(nil), read.NativeFrontier...),
		Selection: space.TorahQuoteSelection{BlockID: selected.ID, StateWriter: selected.StateWriter,
			ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
		Placement: placement, QuoteDirection: direction,
		QuoteUTF8: []byte("שלום 🧭 [ציטוט] **מילולי** e\u0301"),
		// Frozen defining output of the ORIGINAL host escapeLiteral operation.
		// No native-test formatter or alternative inline parser is introduced.
		QuoteInlineUTF8: []byte("שלום 🧭 \\[ציטוט\\] \\*\\*מילולי\\*\\* e\u0301"),
		Source: space.TorahQuoteSourceCapture{Contract: space.TorahQuoteSourceCaptureContract,
			ProviderID: "synthetic.original-provider/é/e\u0301", Encoding: encoding,
			OriginalCarrier:          []byte("{\"futureVersion\":97,\"opaque\":[\"é\",\"e\\u0301\"],\"original\":\"unchanged bytes\"}"),
			OriginalAnchorCapture:    []byte{0xff, 0, 7, 0x80},
			OriginalProviderRevision: []byte("catalog=3; data=5; editor=7; snapshot=separate-domain")},
	}
	if placement == space.TorahQuoteBeforeTarget {
		request.TargetBlockID = f.blockID
	}
	return request
}

func torahStoreInput(t *testing.T, source *space.TorahQuoteInsertionPreparationSource) space.TorahQuoteInsertionInput {
	t.Helper()
	require.NotNil(t, source)
	require.Equal(t, space.TorahQuoteInsertionContract, source.Contract)
	require.True(t, source.CurrentStoreWriterCheckedAtCapture)
	require.False(t, source.CurrentWriterLeaseGranted)
	input := space.TorahQuoteInsertionInput{Contract: space.TorahQuoteInsertionContract,
		Binding: source.Binding, Compound: source.Compound}
	// The SAME complete operation survives owner restart; a later phase never
	// captures a new baseline or creates a replacement operation identity.
	raw, err := json.Marshal(input)
	require.NoError(t, err)
	var owned space.TorahQuoteInsertionInput
	require.NoError(t, json.Unmarshal(raw, &owned))
	require.Equal(t, input, owned)
	return owned
}

func torahStoreReceipt(t *testing.T, observation *space.TorahQuoteInsertionObservation,
	input space.TorahQuoteInsertionInput, observed bool) *space.TorahQuoteInsertionReceipt {
	t.Helper()
	require.NotNil(t, observation)
	require.Equal(t, space.TorahQuoteInsertionContract, observation.Contract)
	receipt := observation.Receipt
	require.NotNil(t, receipt)
	require.NotNil(t, receipt.Record)
	record := receipt.Record
	require.Equal(t, space.TorahQuoteInsertionContract, receipt.Contract)
	require.Equal(t, space.TorahQuoteInsertionContract, record.Contract)
	require.Equal(t, space.TorahQuoteEditorGrammar, record.Grammar)
	require.Equal(t, input.Binding, record.Binding)
	require.Equal(t, input.Compound.Group.Epoch, record.EpochCID)
	require.Equal(t, input.Compound.Baseline.SeedActivationCID, record.SeedActivationCID)
	require.Equal(t, input.Compound.Baseline.SeedSHA256, record.SeedSHA256)
	require.Equal(t, input.Compound.Baseline.ProjectionSHA256, record.ExpectedProjectionSHA256)
	require.Equal(t, input.Compound.Baseline.NativeParents, record.NativeParents)
	require.Len(t, record.NativeRecordIDs, 2)
	require.Zero(t, receipt.BirthOrdinal)
	require.Equal(t, record.NativeRecordIDs[1], receipt.FinalBlockID)
	require.NotEmpty(t, record.ChangeID)
	require.NotEmpty(t, record.RawSHA256)
	require.NotEmpty(t, receipt.InputSHA256)
	require.NotEmpty(t, receipt.SourceSHA256)
	require.Equal(t, observed, record.NativeRecordObserved)
	require.False(t, record.ProjectionQualified)
	require.False(t, record.CurrentWriterLeaseGranted)
	require.False(t, record.GlobalConflictAcceptanceFinal)
	if observed {
		require.Equal(t, "stored-awaiting-current-read", record.State)
		require.Equal(t, "ready", observation.CurrentState)
		require.NotNil(t, observation.Current)
		require.Equal(t, "applied-provisionally", string(observation.Current.Outcome.Status))
		require.Equal(t, record.ChangeID, observation.Current.Outcome.ChangeID)
		require.Equal(t, space.TorahQuoteTargetActive, observation.Current.FinalTargetState)
		require.True(t, observation.Current.FinalTargetReachable)
		require.True(t, observation.Current.CurrentSignedFrontierVerified)
		require.True(t, observation.Current.WholeGroupSemanticsVerified)
		require.True(t, observation.Current.AtomicallyPublished)
		require.True(t, observation.Current.Provisional)
		require.False(t, observation.Current.CurrentWriterLeaseGranted)
		require.False(t, observation.Current.GlobalConflictAcceptanceFinal)
	} else {
		require.Equal(t, "prepared", record.State)
		require.Equal(t, "unavailable", observation.CurrentState)
		require.Nil(t, observation.Current)
	}
	return receipt
}

// Marshal the COMPLETE public DTO. The original two local replay counters are
// explicitly local observation data and may change on cold replay; every
// shared byte, block order, outcome, lineage, unknown cell and native ID stays.
func torahStoreSharedRead(t *testing.T, value *space.TorahQuoteAssociationRead) []byte {
	t.Helper()
	copyValue := *value
	copyEditor := *value.Editor
	copyEditor.LocalAddSeq, copyEditor.LocalApplySeq = 0, 0
	copyValue.Editor = &copyEditor
	raw, err := json.Marshal(copyValue)
	require.NoError(t, err)
	return raw
}

func TestTorahQuoteActualANYStorePreparedReopenAndCompoundRead(t *testing.T) {
	for _, kind := range []string{"creation-v2", "source-v1"} {
		t.Run(kind, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			var creation space.ManagedDocumentCreation
			var sourceInput space.ManagedSourceInput
			var sourceCreation space.ManagedSourceResult
			if kind == "creation-v2" {
				f, creation = managedStructuralStorePlain(t)
			} else {
				f, sourceInput, sourceCreation = sourceStructuralActualStore(t)
			}
			assetBytes := []byte{0, 1, 0xff, 0x80, 0, 7, 0x0a}
			upload, asset := managedStructuralStoreAsset(t, f, assetBytes)
			legacy, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
			require.NoError(t, err)
			f.epochInput = managedStructuralStoreSeed(t, f, "quote-"+kind)
			reserved, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			require.Equal(t, reserved.ChangeID, f.epoch.ChangeID)
			original := f.read()
			require.Len(t, original.Blocks, 1)
			originalContent := bytes.Clone(original.Blocks[0].CanonicalContent)
			firstQuoteRead := torahStoreRead(t, f)
			require.Empty(t, firstQuoteRead.Effects)
			require.Equal(t, original.ProjectionSHA256, firstQuoteRead.Editor.ProjectionSHA256,
				"the new grammar must keep the exact original projection digest before any carrier")
			require.Equal(t, original.NativeFrontier, firstQuoteRead.Editor.NativeFrontier)
			require.Equal(t, original.Blocks, firstQuoteRead.Editor.Blocks)

			var retainedInputs []space.TorahQuoteInsertionInput
			var retainedReceipts []*space.TorahQuoteInsertionReceipt
			cases := []struct {
				direction space.TorahQuoteDirection
				placement space.TorahQuotePlacement
				encoding  space.TorahQuoteSourceEncoding
			}{
				{space.TorahQuoteDirectionNatural, space.TorahQuoteBeforeTarget, space.TorahQuotePinkhaPayload},
				{space.TorahQuoteDirectionLeftToRight, space.TorahQuoteAfterLastVisible, space.TorahQuoteOtzariaLocator},
				{space.TorahQuoteDirectionRightToLeft, space.TorahQuoteBeforeTarget, space.TorahQuoteOtzariaActionRef},
			}
			for index, test := range cases {
				before := torahStoreRead(t, f)
				request := torahStoreCapture(t, f, before.Editor, "quote-"+kind+"-"+string(test.direction),
					test.placement, test.direction, test.encoding)
				service := torahStoreService(t, f)
				capture, err := service.CaptureTorahQuoteInsertion(f.ctx, request)
				require.NoError(t, err)
				input := torahStoreInput(t, capture)
				require.Equal(t, before.Editor.ProjectionSHA256, input.Compound.Baseline.ProjectionSHA256)
				require.Equal(t, request.Source, input.Compound.Source)
				require.Nil(t, input.Compound.Source.Annotation, "quote-only capture never invents an annotation UUID")
				prepared, err := service.PrepareTorahQuoteInsertion(f.ctx, input)
				require.NoError(t, err)
				firstReceipt := torahStoreReceipt(t, prepared, input, false)
				require.Equal(t, torahStoreSharedRead(t, before), torahStoreSharedRead(t, torahStoreRead(t, f)),
					"capture and first reservation cannot append or publish a provisional birth")
				if index == 0 {
					f.close()
					f.open()
					service = torahStoreService(t, f)
					status, err := service.TorahQuoteInsertionStatus(f.ctx, input)
					require.NoError(t, err)
					require.Equal(t, prepared, status, "the actual original journal retains its entire first envelope across owner reopen")
				}
				stored, err := service.CommitTorahQuoteInsertion(f.ctx, input)
				require.NoError(t, err)
				receipt := torahStoreReceipt(t, stored, input, true)
				require.Equal(t, firstReceipt.Record.ChangeID, receipt.Record.ChangeID)
				require.Equal(t, firstReceipt.Record.RawSHA256, receipt.Record.RawSHA256)
				require.Equal(t, firstReceipt.InputSHA256, receipt.InputSHA256)
				require.Equal(t, firstReceipt.FinalBlockID, receipt.FinalBlockID)
				after := torahStoreRead(t, f)
				require.Len(t, after.Editor.Blocks, index+2)
				require.Len(t, after.Effects, index+1)
				require.Equal(t, []string{receipt.Record.ChangeID}, after.Editor.NativeFrontier)
				var effect *space.TorahQuoteEffect
				for i := range after.Effects {
					if after.Effects[i].ChangeID == receipt.Record.ChangeID {
						effect = &after.Effects[i]
					}
				}
				require.NotNil(t, effect)
				require.Equal(t, input.Binding.OperationID, effect.OperationID)
				require.Equal(t, input.Binding.AccountID, effect.Creator)
				require.Equal(t, receipt.InputSHA256, effect.InputSHA256)
				require.Equal(t, receipt.SourceSHA256, effect.SourceSHA256)
				require.Equal(t, structuralStoreDigest(string(effect.SourceCaptureBytes)), effect.SourceSHA256)
				require.Equal(t, input.Compound.Source, effect.Source)
				require.Equal(t, input.Compound.QuoteUTF8, effect.QuoteUTF8)
				require.Equal(t, test.direction, effect.QuoteDirection)
				require.Equal(t, receipt.FinalBlockID, effect.FinalBlockID)
				require.Equal(t, space.TorahQuoteTargetActive, effect.CurrentTargetState)
				quote := torahStoreBlock(t, after.Editor, receipt.FinalBlockID)
				require.Equal(t, "quote", quote.Type)
				require.Equal(t, string(request.QuoteInlineUTF8), quote.RawText)
				require.Equal(t, string(request.QuoteUTF8), quote.DisplayText)
				require.Empty(t, quote.Marks)
				canonical, err := (&anyenc.Parser{}).Parse(quote.CanonicalContent)
				require.NoError(t, err)
				require.Equal(t, string(test.direction), canonical.GetString("style", "pinkhaWritingDirection"))
				require.Equal(t, "natural", canonical.GetString("style", "pinkhaTextAlignment"))
				if test.placement == space.TorahQuoteAfterLastVisible {
					require.Equal(t, receipt.FinalBlockID, after.Editor.Blocks[len(after.Editor.Blocks)-1].ID)
				} else {
					positions := map[string]int{}
					for i, block := range after.Editor.Blocks {
						positions[block.ID] = i
					}
					require.Equal(t, positions[f.blockID]-1, positions[receipt.FinalBlockID])
				}
				require.Equal(t, originalContent, torahStoreBlock(t, after.Editor, f.blockID).CanonicalContent,
					"selection is a precondition; original unknown bytes and the selected paragraph are not rewritten")
				beforeReplay := torahStoreSharedRead(t, after)
				replayed, err := service.CommitTorahQuoteInsertion(f.ctx, input)
				require.NoError(t, err)
				replayedReceipt := torahStoreReceipt(t, replayed, input, true)
				require.Equal(t, receipt.Record.ChangeID, replayedReceipt.Record.ChangeID)
				require.Equal(t, receipt.Record.RawSHA256, replayedReceipt.Record.RawSHA256)
				require.Equal(t, beforeReplay, torahStoreSharedRead(t, torahStoreRead(t, f)), "exact replay cannot append a second head or birth")
				_, err = f.api.ReadStructuralEditor(f.ctx, space.StructuralEditorReadRequest{
					Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID})
				require.Error(t, err, "the strict old-v2 reader must refuse a frontier containing the new carrier")
				retainedInputs = append(retainedInputs, input)
				retainedReceipts = append(retainedReceipts, receipt)
			}

			final := torahStoreRead(t, f)
			shared := torahStoreSharedRead(t, final)
			f.close()
			f.open()
			require.Equal(t, shared, torahStoreSharedRead(t, torahStoreRead(t, f)), "complete shared native state survives a real owner reopen")
			for index, input := range retainedInputs {
				status, err := torahStoreService(t, f).TorahQuoteInsertionStatus(f.ctx, input)
				require.NoError(t, err)
				receipt := torahStoreReceipt(t, status, input, true)
				require.Equal(t, retainedReceipts[index].Record.ChangeID, receipt.Record.ChangeID)
				require.Equal(t, retainedReceipts[index].Record.RawSHA256, receipt.Record.RawSHA256)
			}
			require.Equal(t, shared, torahStoreSharedRead(t, torahStoreRead(t, f)), "status never prepares, refreshes CAS or appends")
			currentLegacy, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
			require.NoError(t, err)
			require.Equal(t, legacy, currentLegacy)
			_, sequence, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
			require.NoError(t, err)
			text, err := json.Marshal(f.originalText)
			require.NoError(t, err)
			_, err = editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
				editor.PatchInput{Set: map[string]json.RawMessage{"text": text}, IfUnchangedSince: &sequence})
			require.Error(t, err, "even an exact stale legacy no-op cannot become structural write authority")
			assets := f.sp.(space.ManagedDocumentAssets)
			recovered, err := assets.AttachManagedAsset(f.ctx, f.objectID, upload, assetBytes, nil)
			require.NoError(t, err)
			require.Equal(t, asset, recovered)
			readAsset, readBytes, err := assets.ReadManagedAsset(f.ctx, f.objectID, asset.FileID)
			require.NoError(t, err)
			require.Equal(t, asset, readAsset)
			require.Equal(t, assetBytes, readBytes)
			if kind == "creation-v2" {
				identity, err := space.ReadManagedDocumentIdentity(f.ctx, f.sp, f.objectID)
				require.NoError(t, err)
				require.Equal(t, creation.LogicalID, identity.LogicalID)
				require.Equal(t, creation.ObjectID, identity.ObjectID)
			} else {
				identity, err := space.InspectManagedSource(f.ctx, f.sp, f.objectID)
				require.NoError(t, err)
				require.Equal(t, sourceCreation.Identity, identity.Identity)
				require.Equal(t, sourceInput.Source, identity.Identity.Scope.Key)
				require.Equal(t, "unavailable", identity.CurrentState)
				require.Nil(t, identity.CurrentReference)
				historical, err := space.RecoverManagedSource(f.ctx, f.sp, sourceInput)
				require.NoError(t, err)
				require.Equal(t, sourceCreation.ChangeID, historical.ChangeID)
				require.Equal(t, sourceCreation.Fingerprint, historical.Fingerprint)
				require.Equal(t, "signedLocalCommit", historical.Acknowledgement)
				require.Equal(t, "unavailable", historical.CurrentState)
				require.Nil(t, historical.CurrentReference)
			}
			require.Equal(t, shared, torahStoreSharedRead(t, torahStoreRead(t, f)))
		})
	}
}
