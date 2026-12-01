package object

import (
	"context"
	"path/filepath"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/stretchr/testify/require"
)

func TestManagedSourceProjectionPreservesOriginalTraceMetadata(t *testing.T) {
	ctx := context.Background()
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "native-projection.db"), nil)
	require.NoError(t, err)
	defer db.Close()
	ctrl, err := crdt.NewController(ctx, "synthetic-native-root", db, crdt.HandlerReg{
		Name: "editor_blocks", Handler: crdt.DefaultHandler{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	payload := anyenc.MustParseJson(`{"type":"paragraph","text":"בראשית","nav":{"parentId":"","pos":"O"}}`)
	change := crdt.Change{ObjectId: "synthetic-native-root", Dataset: "editor_blocks", DataVersion: "v1",
		ChangeId: "synthetic-native-change", VersionId: "1", AddSeq: 1, Timestamp: 1,
		TraceIds: []string{"actual-original-controller-trace"},
		Records: []crdt.RecordChange{{Id: "synthetic-source-projection", Upsert: true,
			Ops: []crdt.Op{{Type: crdt.OpSet, Payload: payload}}}}}
	require.NoError(t, ctrl.ApplyChange(ctx, change))
	block := ctrl.Get(ctx, "editor_blocks", "synthetic-source-projection")
	require.NotNil(t, block)
	require.NotNil(t, block.Get(crdt.TracesKey), "the original controller must supply its reserved metadata")
	snapshot := ManagedSourceSnapshot{ObjectRow: anyenc.MustParseJson(`{"any":{"type":"page","name":"synthetic"}}`), Projection: block}
	require.True(t, sourceProjectionEditable(snapshot), "original native trace metadata is not unsupported editor content")
	arena := &anyenc.Arena{}
	block.Set("futureRichUserField", arena.NewString("opaque data must remain protected"))
	require.False(t, sourceProjectionEditable(snapshot), "unknown user content still refuses import editing")
}
