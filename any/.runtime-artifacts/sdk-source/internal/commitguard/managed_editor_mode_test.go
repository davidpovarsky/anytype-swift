package commitguard

import (
	"bytes"
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/stretchr/testify/require"
)

func TestManagedEditorModeObservesControlsAndFencesGenericAppend(t *testing.T) {
	f := newManagedStructuralFixture(t)
	reader := f.keys.SignKey.GetPublic()
	before, err := ObserveManagedDocumentMode(context.Background(), f.tree, reader)
	require.NoError(t, err)
	require.False(t, before.HasStructuralControls)
	stale, _, err := ManagedDocumentContext(context.Background(), f.tree, reader)
	require.NoError(t, err)
	payload := []byte("signed structural DATA; this mode test does not certify its projection")
	raw, stamp := managedStructuralRaw(t, f, f.keys.SignKey, payload)
	bound, _, err := ManagedStructuralPreparedContext(context.Background(), f.tree, reader, raw,
		payload, structural.EditorEpochNativeDataType, stamp)
	require.NoError(t, err)
	_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.NoError(t, err)
	observed, err := ObserveManagedDocumentMode(context.Background(), f.tree, reader)
	require.NoError(t, err)
	require.True(t, observed.HasStructuralControls)
	require.Equal(t, []string{raw.Id}, observed.NativeFrontier)
	_, _, err = ManagedDocumentContext(context.Background(), f.tree, reader)
	require.ErrorIs(t, err, ErrManagedStructuralModeRequired)
	_, err = f.tree.AddContent(stale, objecttree.SignableChangeContent{
		Key: f.keys.SignKey, DataType: "objects", Data: []byte("stale generic writer")})
	require.ErrorIs(t, err, ErrManagedEditorModeUnavailable)
	require.Equal(t, observed.NativeFrontier, f.tree.Heads(),
		"a generic context captured before activation cannot append against the new native parent")
}

type managedModeFaultStorage struct {
	objecttree.Storage
	fault func(context.Context, objecttree.StorageIterator) error
}

func (s managedModeFaultStorage) GetAfterOrder(ctx context.Context, order string, iter objecttree.StorageIterator) error {
	if s.fault != nil {
		return s.fault(ctx, iter)
	}
	return s.Storage.GetAfterOrder(ctx, order, iter)
}

func TestManagedEditorModeRequiresCompleteOriginalStreamAndCurrentReader(t *testing.T) {
	for _, mode := range []string{"truncated", "repeated", "corrupt", "cancelled", "ACL advanced"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedStructuralFixture(t)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, _, err := ManagedDocumentContext(ctx, f.tree, f.keys.SignKey.GetPublic())
			require.NoError(t, err)
			_, err = f.tree.AddContent(bound, objecttree.SignableChangeContent{
				Key: f.keys.SignKey, DataType: "objects", Data: []byte("native header-only DATA fixture")})
			require.NoError(t, err)
			storage := f.tree.(*nativeCommitTree).storage
			original := storage.Storage
			storage.Storage = managedModeFaultStorage{Storage: original, fault: func(c context.Context, iter objecttree.StorageIterator) error {
				first := true
				return original.GetAfterOrder(c, "", func(c context.Context, item objecttree.StorageChange) (bool, error) {
					if first {
						first = false
						switch mode {
						case "truncated":
							_, err := iter(c, item)
							return false, err
						case "repeated":
							if _, err := iter(c, item); err != nil {
								return false, err
							}
						case "corrupt":
							item.RawChange = bytes.Clone(item.RawChange)
							item.RawChange[0] ^= 1
						case "cancelled":
							cancel()
						case "ACL advanced":
							_ = f.addWriter(t)
						}
					}
					return iter(c, item)
				})
			}}
			observed, err := ObserveManagedDocumentMode(ctx, f.tree, f.keys.SignKey.GetPublic())
			require.Error(t, err)
			require.Empty(t, observed.NativeFrontier)
			switch mode {
			case "cancelled":
				require.ErrorIs(t, err, context.Canceled)
			case "ACL advanced":
				require.ErrorIs(t, err, ErrNativeACLChanged)
			default:
				require.ErrorIs(t, err, ErrManagedEditorModeUnavailable)
			}
		})
	}
	t.Run("actual reader and revocation", func(t *testing.T) {
		f := newManagedStructuralFixture(t)
		reader, err := accountdata.NewRandom()
		require.NoError(t, err)
		aclRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
			return f.acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{
				Identity: reader.SignKey.GetPublic(), Permissions: list.AclPermissionsReader, Metadata: []byte("synthetic mode reader")}}})
		})
		observed, err := ObserveManagedDocumentMode(context.Background(), f.tree, reader.SignKey.GetPublic())
		require.NoError(t, err)
		require.False(t, observed.HasStructuralControls)
		f.remove(t, reader.SignKey)
		_, err = ObserveManagedDocumentMode(context.Background(), f.tree, reader.SignKey.GetPublic())
		require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	})
}
