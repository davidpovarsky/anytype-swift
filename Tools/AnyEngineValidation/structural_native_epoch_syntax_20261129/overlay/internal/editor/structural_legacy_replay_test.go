package editor

import (
	"context"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/stretchr/testify/require"
)

// This directly exercises the real module's registration and original handler
// methods. It is not an SDK-native signature/cold-open or projection fixture.
func TestStructuralLegacyReplayUsesActualStatelessEditor(t *testing.T) {
	module := NewModule()
	registration := module.New(handler.ModuleInstance{})
	provider, ok := registration.Handler.(handler.StructuralLegacyReplayProvider)
	require.True(t, ok)
	clone := provider.NewStructuralLegacyReplayHandler()
	_, ok = clone.(blocksHandler)
	require.True(t, ok)
	require.NoError(t, clone.Init(context.Background()))
	require.Equal(t, blocksHandler{}.Indexes(), registration.Indexes)
	require.Equal(t, "editor_blocks-v1", module.DataVersion)
	for _, tc := range []struct {
		name, body string
		accepted   bool
	}{
		{"native-valid", "{\"type\":\"paragraph\",\"text\":\"שלום 🌱\",\"nav\":{\"parentId\":\"\",\"pos\":\"m\"},\"style\":{\"custom\":true}}", true},
		{"empty-position", "{\"type\":\"paragraph\",\"nav\":{\"parentId\":\"\",\"pos\":\"\"}}", false},
		{"unknown-root", "{\"type\":\"paragraph\",\"nav\":{\"parentId\":\"\",\"pos\":\"m\"},\"arbitrary\":true}", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			record := handler.RecordChange{Upsert: true, Ops: []handler.Op{{
				Type: handler.OpSet, Payload: anyenc.MustParseJson(tc.body)}}}
			originalErr := registration.Handler.BeforeCreate(nil, &record, nil)
			cloneErr := clone.BeforeCreate(nil, &record, nil)
			require.Equal(t, originalErr == nil, cloneErr == nil)
			if tc.accepted {
				require.NoError(t, cloneErr)
			} else {
				require.Error(t, cloneErr)
			}
		})
	}
	t.Run("reserved-metadata", func(t *testing.T) {
		op := handler.Op{Type: handler.OpSet, Path: []string{"_ver"}, Payload: anyenc.MustParseJson("{}")}
		record := handler.RecordChange{Id: "existing", Ops: []handler.Op{op}}
		require.Error(t, registration.Handler.BeforeModify(nil, &record, &op, nil))
		require.Error(t, clone.BeforeModify(nil, &record, &op, nil))
	})
	t.Run("ordinary-tombstone", func(t *testing.T) {
		record := handler.RecordChange{Id: "existing", Ops: []handler.Op{{Type: handler.OpDelete}}}
		require.NoError(t, registration.Handler.BeforeDelete(nil, &record, nil))
		require.NoError(t, clone.BeforeDelete(nil, &record, nil))
	})
}
