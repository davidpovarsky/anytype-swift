package commitguard

import (
	"bytes"
	"context"
	cryptorand "crypto/rand"
	"encoding/base64"
	"testing"
	"time"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/stretchr/testify/require"
)

func sourceCapacityOrdinary(t *testing.T, f *sourceStructuralGuardFixture, text string,
	parents []string) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	arena := &anyenc.Arena{}
	return f.signChange(t, crdt.Change{Dataset: "objects", DataVersion: "v1",
		Records: []crdt.RecordChange{{Id: f.tree.Id(), Ops: []crdt.Op{{Type: crdt.OpSet,
			Path: []string{"description"}, Payload: arena.NewString(text)}}}}}, parents)
}

// Actual original native signed storage is grown to each bound. Current
// read/status remains available; only the NEW candidate is refused. This is
// guard qualification, not a claim that these DATA payloads passed editor fold.
func TestManagedSourceStructuralGuardProspectiveHistoryBounds(t *testing.T) {
	t.Run("native node boundary", func(t *testing.T) {
		f := newSourceStructuralGuardFixture(t, true, true)
		ctx := context.Background()
		parents := append([]string(nil), f.tree.Heads()...)
		var changes []*treechangeproto.RawTreeChangeWithId
		for count := f.tree.Len(); count < managedSourceStructuralMaximumNodes-1; count++ {
			raw := sourceCapacityOrdinary(t, f, "bounded original native history", parents)
			changes = append(changes, raw)
			parents = []string{raw.Id}
		}
		_, err := f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: parents, RawChanges: changes})
		require.NoError(t, err)
		require.Equal(t, managedSourceStructuralMaximumNodes-1, f.tree.Len())
		f.witness.NativeFrontier = append([]string(nil), f.tree.Heads()...)
		raw, payload, timestamp := sourceGuardPrepared(t, f)
		bound, _, err := ManagedSourceStructuralPreparedContext(ctx, f.tree, f.signer.GetPublic(), f.witness,
			raw, payload, structural.EditorEpochNativeDataType, timestamp)
		require.NoError(t, err)
		_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{
			NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
		require.NoError(t, err)
		require.Equal(t, managedSourceStructuralMaximumNodes, f.tree.Len())
		f.witness.NativeFrontier = append([]string(nil), f.tree.Heads()...)
		require.NoError(t, CheckManagedSourceStructuralPayload(ctx, f.tree, f.signer.GetPublic(), f.witness,
			raw, payload, structural.EditorEpochNativeDataType, timestamp))
		next, nextPayload, nextTime := sourceGuardPrepared(t, f)
		_, _, err = ManagedSourceStructuralPreparedContext(ctx, f.tree, f.signer.GetPublic(), f.witness,
			next, nextPayload, structural.EditorEpochNativeDataType, nextTime)
		require.ErrorIs(t, err, managedsource.ErrHistoryCapacity)
		has, err := f.tree.Storage().Has(ctx, next.Id)
		require.NoError(t, err)
		require.False(t, has)
		require.Equal(t, []string{raw.Id}, f.tree.Heads())
	})

	t.Run("actual raw bytes plus candidate", func(t *testing.T) {
		f := newSourceStructuralGuardFixture(t, true, true)
		ctx := context.Background()
		total := len(f.tree.Header().RawChange) + len(f.witness.Bootstrap.RawChange) + len(f.witness.Projection.RawChange)
		threshold := min(64<<10, migrationintent.StructuralActivationPayloadBytes/2)
		for step := 0; managedSourceStructuralMaximumTotalBytes-total > threshold; step++ {
			require.Less(t, step, 32)
			remaining := managedSourceStructuralMaximumTotalBytes - total
			data := make([]byte, min(512<<10, (remaining-threshold/2)*3/4))
			_, err := cryptorand.Read(data)
			require.NoError(t, err)
			raw := sourceCapacityOrdinary(t, f, base64.RawStdEncoding.EncodeToString(data), f.tree.Heads())
			require.Less(t, len(raw.RawChange), remaining)
			require.LessOrEqual(t, len(raw.RawChange), managedSourceStructuralMaximumRawBytes)
			_, err = f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
				NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			require.NoError(t, err)
			total += len(raw.RawChange)
		}
		actual := 0
		err := f.tree.Storage().GetAfterOrder(ctx, "", func(_ context.Context, change objecttree.StorageChange) (bool, error) {
			actual += len(change.RawChange)
			return true, nil
		})
		require.NoError(t, err)
		require.Equal(t, total, actual)
		f.witness.NativeFrontier = append([]string(nil), f.tree.Heads()...)
		require.NoError(t, CheckManagedSourceStructuralWitness(ctx, f.tree, f.signer.GetPublic(), f.witness))
		payload := bytes.Repeat([]byte("x"), managedSourceStructuralMaximumTotalBytes-total)
		timestamp := time.Now().Unix()
		raw, err := f.tree.PrepareChange(objecttree.SignableChangeContent{Key: f.signer, Data: payload,
			DataType: migrationintent.StructuralActivationDataset, Timestamp: timestamp, ShouldBeEncrypted: false})
		require.NoError(t, err)
		require.Greater(t, total+len(raw.RawChange), managedSourceStructuralMaximumTotalBytes)
		before := append([]string(nil), f.tree.Heads()...)
		_, _, err = ManagedSourceStructuralPreparedContext(ctx, f.tree, f.signer.GetPublic(), f.witness,
			raw, payload, migrationintent.StructuralActivationDataset, timestamp)
		require.ErrorIs(t, err, managedsource.ErrHistoryCapacity)
		require.Equal(t, before, f.tree.Heads())
		has, err := f.tree.Storage().Has(ctx, raw.Id)
		require.NoError(t, err)
		require.False(t, has)
	})
}
