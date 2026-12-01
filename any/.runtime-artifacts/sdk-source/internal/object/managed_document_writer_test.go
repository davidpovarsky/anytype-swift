package object

import (
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/stretchr/testify/require"
)

func newManagedWriterFixture(t *testing.T) *Object {
	t.Helper()
	o := newObjectRowCASFixtureWithClass(t, commitguard.ManagedDocumentChangeType)
	o.plaintextSpecs = map[string]PlaintextSpec{
		commitguard.ManagedDocumentChangeType: {Datasets: map[string]struct{}{"objects": {}, "editor_blocks": {}}},
	}
	return o
}

// An ordinary SDK writer (no HTTP CAS/current-writer opt-in) must still use
// the actual final native storage/ACL fence for this immutable root class.
func TestManagedDocumentGenericWriteFinalWriterFence(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation"} {
		t.Run(mode, func(t *testing.T) {
			o := newManagedWriterFixture(t)
			writer := blockAddWriter(t, o)
			o.signKey = writer
			_, err := o.LocalWrite(context.Background(), conditionalBlockChange(t, "before", true))
			require.NoError(t, err)
			before := append([]string(nil), o.tree.Heads()...)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			prepared := ""
			o.tree = &blockCommitInterceptor{ObjectTree: o.tree, prepared: func(change objecttree.StorageChange) error {
				prepared = change.Id
				switch mode {
				case "revocation":
					blockRemoveWriter(t, o, writer)
				case "head advance":
					_ = blockAddWriter(t, o)
				case "cancellation":
					cancel()
				}
				return nil
			}}
			_, err = o.LocalWrite(ctx, conditionalBlockChange(t, "must never commit", false))
			switch mode {
			case "revocation":
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			case "head advance":
				require.ErrorIs(t, err, commitguard.ErrNativeACLChanged)
			case "cancellation":
				require.ErrorIs(t, err, context.Canceled)
			}
			require.NotEmpty(t, prepared)
			require.Equal(t, before, o.tree.Heads())
			stored, readErr := o.tree.Storage().Has(context.Background(), prepared)
			require.NoError(t, readErr)
			require.False(t, stored)
			require.Equal(t, "before", o.ctrl.Get(context.Background(), "editor_blocks", "stable-native-block").GetString("text"))
		})
	}
}

func TestManagedDocumentGenericNoopChecksCurrentWriter(t *testing.T) {
	ctx := context.Background()
	o := newManagedWriterFixture(t)
	writer := blockAddWriter(t, o)
	o.signKey = writer
	_, err := o.LocalWrite(ctx, conditionalBlockChange(t, "before", true))
	require.NoError(t, err)
	empty := conditionalBlockChange(t, "", false)
	empty.Records[0].Ops = nil
	heads := append([]string(nil), o.tree.Heads()...)
	result, err := o.LocalWrite(ctx, empty)
	require.NoError(t, err)
	require.Empty(t, result.ChangeId)
	require.Equal(t, heads, o.tree.Heads())
	blockRemoveWriter(t, o, writer)
	_, err = o.LocalWrite(ctx, empty)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	require.Equal(t, heads, o.tree.Heads())
}

func TestManagedDocumentGenericWriteRefusesNativeTombstone(t *testing.T) {
	ctx := context.Background()
	o := newManagedWriterFixture(t)
	_, err := o.LocalWrite(ctx, conditionalBlockChange(t, "before", true))
	require.NoError(t, err)
	o.tree.Lock()
	err = o.tree.Delete()
	o.tree.Unlock()
	require.NoError(t, err)
	require.False(t, o.deleted)
	_, err = o.LocalWrite(ctx, conditionalBlockChange(t, "must never commit", false))
	require.Error(t, err)
}
