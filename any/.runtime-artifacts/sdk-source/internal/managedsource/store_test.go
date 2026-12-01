package managedsource

import (
	"context"
	anystore "github.com/anyproto/any-store/v2"
	"github.com/stretchr/testify/require"
	"path/filepath"
	"testing"
)

func TestSourceIntentIsDurableScopedAndImmutable(t *testing.T) {
	ctx := context.Background()
	id := testIdentity(t)
	binding, err := NewBinding(id, testInput(id))
	require.NoError(t, err)
	path := filepath.Join(t.TempDir(), "original-sdk.db")
	db, err := anystore.Open(ctx, path, nil)
	require.NoError(t, err)
	journal, err := Open(ctx, db, id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, true)
	require.NoError(t, err)
	require.NoError(t, journal.ReserveInput(ctx, binding))
	require.NoError(t, journal.ReserveInput(ctx, binding))
	changed := testInput(id)
	changed.Paragraph = "different exact bytes"
	collision, err := NewBinding(id, changed)
	require.NoError(t, err)
	require.ErrorIs(t, journal.ReserveInput(ctx, collision), ErrCollision)
	require.NoError(t, db.Close())
	db, err = anystore.Open(ctx, path, nil)
	require.NoError(t, err)
	defer db.Close()
	journal, err = Open(ctx, db, id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, false)
	require.NoError(t, err)
	recovered, err := journal.LoadInput(ctx, id, binding.Input.OperationID)
	require.NoError(t, err)
	require.True(t, SameBinding(binding, recovered))
	foreign, err := Open(ctx, db, "foreign-account", id.Scope.NetworkID, id.Scope.SpaceID, true)
	require.NoError(t, err)
	require.ErrorIs(t, foreign.ReserveInput(ctx, binding), ErrScope)
	_, err = Open(ctx, db, id.Scope.AccountID, "foreign-network", id.Scope.SpaceID, false)
	require.ErrorIs(t, err, ErrNotFound)
}
