package managedsource

import (
	"context"
	"path/filepath"
	"strings"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/stretchr/testify/require"
)

func TestSourceOperationManifestBindsAllSourceItems(t *testing.T) {
	ctx := context.Background()
	id := testIdentity(t)
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "native-sdk.db"), nil)
	require.NoError(t, err)
	defer db.Close()
	journal, err := Open(ctx, db, id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, true)
	require.NoError(t, err)
	first, err := NewBinding(id, testInput(id))
	require.NoError(t, err)
	require.NoError(t, journal.ReserveInput(ctx, first))
	key := id.Scope.Key
	key.SourceID += "second"
	secondID, err := NewIdentity(id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, key)
	require.NoError(t, err)
	second, err := NewBinding(secondID, testInput(secondID))
	require.NoError(t, err)
	require.NoError(t, journal.ReserveInput(ctx, second), "one full operation may contain multiple exact source items")
	key.SourceID += "third"
	thirdID, err := NewIdentity(id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, key)
	require.NoError(t, err)
	changed := testInput(thirdID)
	changed.PayloadHash = strings.Repeat("e", 64)
	collision, err := NewBinding(thirdID, changed)
	require.NoError(t, err)
	require.ErrorIs(t, journal.ReserveInput(ctx, collision), ErrCollision)
	_, err = journal.LoadInput(ctx, thirdID, changed.OperationID)
	require.ErrorIs(t, err, ErrNotFound, "manifest failure rolls back item reservation")
}
func TestSourceAdoptionMetadataIsDurableLocalAndImmutable(t *testing.T) {
	ctx := context.Background()
	id := testIdentity(t)
	path := filepath.Join(t.TempDir(), "native-sdk.db")
	db, err := anystore.Open(ctx, path, nil)
	require.NoError(t, err)
	journal, err := Open(ctx, db, id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, true)
	require.NoError(t, err)
	binding, err := NewBinding(id, testInput(id))
	require.NoError(t, err)
	require.NoError(t, journal.ReserveInput(ctx, binding))
	root, err := NativeRoot(id)
	require.NoError(t, err)
	heads := []string{"synthetic-observed-native-head"}
	revision, err := Revision(id, root.Id, heads)
	require.NoError(t, err)
	receipt := &Adoption{Binding: binding, ObjectID: root.Id, Heads: heads, Revision: revision, ProofChangeID: "synthetic-proof-only-metadata-test"}
	require.NoError(t, journal.ReserveAdoption(ctx, receipt))
	altered := *receipt
	altered.ProofChangeID += "-replacement"
	require.ErrorIs(t, journal.ReserveAdoption(ctx, &altered), ErrCollision)
	require.NoError(t, db.Close())
	db, err = anystore.Open(ctx, path, nil)
	require.NoError(t, err)
	defer db.Close()
	journal, err = Open(ctx, db, id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, false)
	require.NoError(t, err)
	recovered, err := journal.LoadAdoption(ctx, binding)
	require.NoError(t, err)
	require.Equal(t, receipt, recovered)
	other := binding.Input
	other.OperationID += "absent"
	absent, err := NewBinding(id, other)
	require.NoError(t, err)
	_, err = journal.LoadAdoption(ctx, absent)
	require.ErrorIs(t, err, ErrNotFound)
}
func TestSourceTitlePreparedEntryUsesOriginalObjectRecord(t *testing.T) {
	id := testIdentity(t)
	root, err := NativeRoot(id)
	require.NoError(t, err)
	revision, err := Revision(id, root.Id, []string{root.Id})
	require.NoError(t, err)
	input := testInput(id)
	input.Previous = &Reference{id.LogicalID, root.Id, id.ProjectionID, revision}
	binding, err := NewBinding(id, input)
	require.NoError(t, err)
	entry := &Prepared{Binding: binding, Stage: "title", ObjectID: root.Id, RecordID: root.Id, ChangeID: "synthetic-native-change",
		Raw: []byte("metadata-shape-only"), Payload: []byte("metadata-shape-only"), Timestamp: 1, Parents: []string{root.Id}}
	require.NoError(t, entry.Validate())
	entry.RecordID = id.ProjectionID
	require.ErrorIs(t, entry.Validate(), ErrCorrupt)
}
