package object

import (
	"bytes"
	"context"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
)

func completeNativeRequest(t *testing.T, f *activationNativeFixture, epoch, label, writeID string,
	rowIDs []string) StructuralEditorGroupRequest {
	t.Helper()
	source, err := f.obj.CaptureStructuralEditorCompleteSource(f.ctx, epoch, rowIDs,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	identity := f.journal.Identity()
	read := source.Window.Editor
	field, err := structuralSeedCellName("value", []string{"text"})
	require.NoError(t, err)
	return StructuralEditorGroupRequest{
		Binding: migrationintent.StructuralEditorGroupBinding{StoreID: identity.StoreID, AccountID: identity.AccountID,
			SpaceID: identity.SpaceID, ObjectID: f.obj.Id(), OperationID: migrationintent.Digest([]byte(label))},
		EpochCID: epoch, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256,
		ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...),
		Group: structural.Group{Epoch: epoch, Kind: structural.Edit, Guards: source.Guards,
			Writes: []structural.Write{{ID: writeID, Field: field, Present: true, Value: (&anyenc.Arena{}).NewString("גוף חדש").MarshalTo(nil)}}},
		HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits(),
	}
}

// Native-authority component: original signed managed root/ACL/tree, real
// journal and actual prepared worker. It deliberately bypasses the public
// request factory to prove the final native admission owns these restrictions.
func TestStructuralEditorCompleteNativeQuoteGuardsAndFutureBounds(t *testing.T) {
	f := newTorahQuoteNativeFixture(t)
	epoch := torahNativeEpoch(t, f, t.Name())
	quote := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, "complete-native-source"))
	stored := torahNativeCommit(t, f, torahNativeRequest(t, f, quote))
	_, _, quoteID, ok := stored.TorahQuoteRecordEvidence()
	require.True(t, ok)
	before := torahNativeSharedRead(t, torahNativeRead(t, f, epoch))
	appends := f.storage.appends
	for _, name := range []string{"type-replacement", "split", "consume", "inverse"} {
		t.Run(name, func(t *testing.T) {
			writeID, rows := quoteID, []string{quoteID}
			if name == "consume" {
				writeID, rows = f.seedRecordID, []string{f.seedRecordID, quoteID}
			}
			request := completeNativeRequest(t, f, epoch, "native-refuse-"+name, writeID, rows)
			switch name {
			case "type-replacement":
				field, err := structuralSeedCellName("value", []string{"type"})
				require.NoError(t, err)
				request.Group.Writes[0].Field = field
				request.Group.Writes[0].Value = (&anyenc.Arena{}).NewString("paragraph").MarshalTo(nil)
			case "split":
				request.Group.Kind = structural.Structural
				birth := structural.Birth{}
				for _, field := range request.Group.Guards[0].Fields {
					if strings.HasPrefix(field.Name, "native-seed-v1/meta/") {
						continue
					}
					birth.Fields = append(birth.Fields, structural.Value{Name: field.Name, Present: field.Present, Bytes: bytes.Clone(field.Value)})
				}
				request.Group.Births = []structural.Birth{birth}
			case "consume":
				request.Group.Kind = structural.Structural
				request.Group.Consumes = []string{quoteID}
			case "inverse":
				request.Group.Kind = structural.Undo
				request.Group.InverseOf = stored.ChangeID
			}
			request.grammar = completeWindowEditorGroup // package-internal bypass attempt, not an authority fixture
			value, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
			require.ErrorIs(t, err, ErrStructuralEditorCompleteUnsupported)
			require.Nil(t, value)
			_, err = f.journal.LoadStructuralEditorComplete(f.ctx, request.Binding)
			require.ErrorIs(t, err, migrationintent.ErrNotFound)
			require.Equal(t, appends, f.storage.appends)
			require.Equal(t, before, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
		})
	}

	request := completeNativeRequest(t, f, epoch, "complete-future-bound", f.seedRecordID, []string{f.seedRecordID})
	request.HistoryLimits.Nodes = f.obj.Tree().Len()
	_, err := f.obj.CaptureStructuralHistory(f.ctx, f.obj.Id(), request.HistoryLimits)
	require.NoError(t, err, "the exact current complete prefix fits; only the prospective append exceeds the bound")
	request, err = OwnStructuralEditorCompleteGroupRequest(request)
	require.NoError(t, err)
	value, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.ErrorIs(t, err, ErrStructuralHistoryBound)
	require.Nil(t, value)
	_, err = f.journal.LoadStructuralEditorComplete(f.ctx, request.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound)
	require.Equal(t, appends, f.storage.appends)
	require.Equal(t, before, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))

	request = completeNativeRequest(t, f, epoch, "complete-cancelled", f.seedRecordID, []string{f.seedRecordID})
	request, err = OwnStructuralEditorCompleteGroupRequest(request)
	require.NoError(t, err)
	cancelled, cancel := context.WithCancel(f.ctx)
	cancel()
	value, err = f.obj.PrepareStructuralEditorGroup(cancelled, f.journal, request)
	require.ErrorIs(t, err, context.Canceled)
	require.Nil(t, value)
	_, err = f.journal.LoadStructuralEditorComplete(f.ctx, request.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound)
	require.Equal(t, appends, f.storage.appends)
	_, err = f.obj.CaptureStructuralEditorGroupSource(f.ctx, epoch, []string{f.seedRecordID},
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.Error(t, err, "old v2 capture remains strict after the signed compound")

	// Genuine signed remote-input component, not a P2P delivery claim. A new
	// ordinary edit must retain the entire three-variant operation closure,
	// including the non-applied quote births; it cannot filter them into v2.
	duplicate := torahNativeSign(t, f, quote, quote.Baseline.NativeParents, time.Now().Unix()+10)
	changed := torahNativeClone(t, quote)
	changed.Source.OriginalCarrier = []byte(`{"different":"owned original source variant"}`)
	variant := torahNativeSign(t, f, changed, quote.Baseline.NativeParents, time.Now().Unix()+11)
	torahNativeIngest(t, f, duplicate, variant)
	collision := torahNativeRead(t, f, epoch)
	require.Len(t, collision.Effects, 3)
	require.Len(t, collision.Editor.Blocks, 1)
	for _, effect := range collision.Effects {
		require.Equal(t, structural.TorahQuoteOperationCollision, effect.CurrentOutcome.Code)
		require.Equal(t, structural.TorahQuoteTargetUnborn, effect.CurrentTargetState)
	}
	request = completeNativeRequest(t, f, epoch, "complete-retains-all-collisions", f.seedRecordID, []string{f.seedRecordID})
	request, err = OwnStructuralEditorCompleteGroupRequest(request)
	require.NoError(t, err)
	prepared, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.False(t, prepared.NativeRecordObserved)
	committed, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.True(t, committed.NativeRecordObserved)
	require.True(t, committed.CompleteWindowRecordEvidence())
	require.Equal(t, structural.EditorLifecycleDataVersion, committed.Grammar)
	require.Equal(t, prepared.ChangeID, committed.ChangeID)
	after := torahNativeRead(t, f, epoch)
	require.Equal(t, collision.Effects, after.Effects)
	require.Len(t, after.Editor.Blocks, 1)
	require.Equal(t, "גוף חדש", after.Editor.Blocks[0].RawText)
}
