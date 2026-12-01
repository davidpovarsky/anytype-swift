package crdt

import (
	"context"
	"path/filepath"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/stretchr/testify/require"
)

func TestNativeGuardLookupColdCollectionInsideReadTx(t *testing.T) {
	ctx := context.Background()
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "cold.db"), nil)
	require.NoError(t, err)
	defer db.Close()
	coll, err := db.Collection(ctx, "target_editor_blocks")
	require.NoError(t, err)
	row := anyenc.MustParseJson(`{"id":"stable-block","text":"cold stored block"}`)
	require.NoError(t, coll.Insert(ctx, row))
	// A new controller has handlers but has not opened the existing per-object
	// collection. Lookup's normal openForRead can initialize schema/indexes;
	// this guarded path must only open/read it under the existing ReadTx.
	controller, err := NewController(ctx, "target", db, HandlerReg{Name: "editor_blocks", Handler: DefaultHandler{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	tx, err := db.ReadTx(ctx)
	require.NoError(t, err)
	defer tx.Commit()
	got, err := controller.GuardLookup(tx.Context(), "editor_blocks", "stable-block")
	require.NoError(t, err)
	require.Equal(t, "cold stored block", string(got.GetStringBytes("text")))
	missing, err := controller.GuardLookup(tx.Context(), "editor_blocks", "missing")
	require.NoError(t, err)
	require.Nil(t, missing)
	unknown, err := controller.GuardLookup(tx.Context(), "unknown_dataset", "missing")
	require.NoError(t, err)
	require.Nil(t, unknown)
}
