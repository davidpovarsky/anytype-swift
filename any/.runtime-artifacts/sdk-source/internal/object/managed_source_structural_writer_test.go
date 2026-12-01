package object

import (
	"bytes"
	"context"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/stretchr/testify/require"
)

// A generic no-op is a successful editor operation only while the original
// legacy projection remains the current editor authority. The signed seed is
// DATA from the existing source proof fixture, not a claim of prepared-fold
// acceptance. Exact historical reconciliation has its separate earlier route.
func TestManagedSourceStructuralGenericNoopRefusesLegacyProjection(t *testing.T) {
	f, pair := sourceStructuralFixture(t)
	ctx := context.Background()
	empty := crdt.Change{Dataset: "editor_blocks", DataVersion: "v1",
		Records: []crdt.RecordChange{{Id: f.identity.ProjectionID}}}
	initialHeads := append([]string(nil), f.object.tree.Heads()...)
	result, err := f.object.LocalWrite(ctx, empty)
	require.NoError(t, err)
	require.Empty(t, result.ChangeId)
	require.Equal(t, initialHeads, f.object.tree.Heads())

	originalProjection := bytes.Clone(pair[1].RawChange)
	seed, _ := sourceStructuralSeed(t, f, []string{pair[1].Id},
		[]string{f.object.Id(), pair[0].Id, pair[1].Id}, nil)
	f.ingest(t, seed)
	head := append([]string(nil), f.object.tree.Heads()...)
	arena := &anyenc.Arena{}
	equalText := crdt.Change{Dataset: "editor_blocks", DataVersion: "v1",
		Records: []crdt.RecordChange{{Id: f.identity.ProjectionID, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"text"}, Payload: arena.NewString(f.input.Paragraph),
		}}}}}
	for _, input := range []struct {
		name   string
		change crdt.Change
	}{{"empty operation", empty}, {"same visible text", equalText}} {
		t.Run(input.name, func(t *testing.T) {
			result, err := f.object.LocalWrite(ctx, input.change)
			require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
			require.Empty(t, result.ChangeId)
			require.Equal(t, head, f.object.tree.Heads())
			require.Equal(t, f.input.Paragraph,
				f.object.ctrl.Get(ctx, "editor_blocks", f.identity.ProjectionID).GetString("text"))
		})
	}
	stored, err := f.object.tree.Storage().Get(ctx, pair[1].Id)
	require.NoError(t, err)
	require.Equal(t, originalProjection, stored.RawChange)
}
