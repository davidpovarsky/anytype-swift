package spaceobjects

import (
	"context"
	"errors"
	"fmt"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/properties"
	"github.com/stretchr/testify/require"
)

func definitionNoop(f *definitionFixture, owner string) crdt.Change {
	return crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", NativeObjectPolicy: true,
		NativeConditionalNoop: true, NativeDefinitionOwners: []string{owner},
		Records: []crdt.RecordChange{{Id: f.target.Id()}}}
}
func addNoopCollection(t *testing.T, f *definitionFixture, attach bool) *object.Object {
	t.Helper()
	c := f.makeObject("extra actual collection")
	_, err := c.LocalWrite(context.Background(), crdt.Change{Dataset: "objects", DataVersion: "fixture-v1",
		Records: []crdt.RecordChange{{Id: c.Id(), Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet,
			Payload: anyenc.MustParseJson(fmt.Sprintf(`{"spaceId":%q,"any":{"type":"__collection__"}}`, f.store.spaceId))}}}}})
	require.NoError(t, err)
	if attach {
		_, err = f.target.LocalWrite(context.Background(), crdt.Change{Dataset: "objects", DataVersion: "fixture-v1",
			Records: []crdt.RecordChange{{Id: f.target.Id(), Ops: []crdt.Op{{Type: crdt.OpSet,
				Payload: anyenc.MustParseJson(fmt.Sprintf(`{"any.collections":[%q]}`, c.Id()))}}}}})
		require.NoError(t, err)
	}
	return c
}

func TestNativeConditionalPropertyNoopKeepsHistoryAndAllDefinitionLocks(t *testing.T) {
	ctx := context.Background()
	f := newDefinitionFixture(t)
	collection := addNoopCollection(t, f, true)
	row := f.target.Controller().Get(ctx, "objects", f.target.Id())
	before := row.String()
	seq := uint64(row.GetInt(crdt.ApplySeqField))
	require.NotZero(t, seq)
	heads := append([]string(nil), f.target.Tree().Heads()...)
	storageWrites, callbacks := 0, 0
	f.beforeStorage = func() { storageWrites++ }
	ch := definitionNoop(f, collection.Id())
	ch.NativeDefinitionValidation = func() error {
		callbacks++
		for _, tracker := range f.trackers {
			require.EqualValues(t, 1, tracker.held.Load())
		}
		return nil
	}
	for range 2 {
		result, err := f.target.LocalWriteIfObject(ctx, ch, seq)
		require.NoError(t, err)
		require.Empty(t, result.ChangeId)
		require.Empty(t, result.VersionId)
		require.Zero(t, result.ApplySeq)
		require.Equal(t, []string{f.target.Id()}, result.RecordIds)
		require.Equal(t, before, f.target.Controller().Get(ctx, "objects", f.target.Id()).String())
		require.Equal(t, heads, f.target.Tree().Heads())
	}
	require.Equal(t, 2, callbacks)
	require.Zero(t, storageWrites)
	refused := errors.New("current locked descriptor refuses")
	ch.NativeDefinitionValidation = func() error { return refused }
	_, err := f.target.LocalWriteIfObject(ctx, ch, seq)
	require.ErrorIs(t, err, refused)
	require.Zero(t, storageWrites)
	require.Equal(t, heads, f.target.Tree().Heads())
	_, members, discover, err := nativeMembership(f.target.Controller().Get(ctx, "objects", f.target.Id()), &ch)
	require.NoError(t, err)
	require.True(t, discover)
	require.Equal(t, []string{collection.Id()}, members)
}

func TestNativeConditionalPropertyNoopRejectsUnknownUnattachedAndRemovedDefinitions(t *testing.T) {
	for _, mode := range []string{"unknown owner", "unattached owner", "removed collection", "retyped collection", "removed target", "removed type"} {
		t.Run(mode, func(t *testing.T) {
			ctx := context.Background()
			f := newDefinitionFixture(t)
			collection := addNoopCollection(t, f, mode != "unattached owner")
			row := f.target.Controller().Get(ctx, "objects", f.target.Id())
			seq := uint64(row.GetInt(crdt.ApplySeqField))
			owner := f.owner.Id()
			switch mode {
			case "unknown owner":
				owner = "not-a-loaded-definition"
			case "unattached owner":
				owner = collection.Id()
			case "removed collection":
				collection.Tree().Lock()
				err := collection.Tree().Delete()
				collection.Tree().Unlock()
				require.NoError(t, err)
			case "retyped collection":
				_, err := collection.LocalWrite(ctx, crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", Records: []crdt.RecordChange{{Id: collection.Id(), Ops: []crdt.Op{{Type: crdt.OpSet, Payload: anyenc.MustParseJson(fmt.Sprintf(`{"any.type":%q}`, f.owner.Id()))}}}}})
				require.NoError(t, err)
			case "removed target":
				f.target.Tree().Lock()
				err := f.target.Tree().Delete()
				f.target.Tree().Unlock()
				require.NoError(t, err)
			case "removed type":
				f.owner.Tree().Lock()
				err := f.owner.Tree().Delete()
				f.owner.Tree().Unlock()
				require.NoError(t, err)
			}
			heads := append([]string(nil), f.target.Tree().Heads()...)
			writes := 0
			f.beforeStorage = func() { writes++ }
			_, err := f.target.LocalWriteIfObject(ctx, definitionNoop(f, owner), seq)
			require.Error(t, err)
			if mode == "unattached owner" {
				require.ErrorIs(t, err, properties.ErrWrongSlot)
			}
			require.Zero(t, writes)
			require.Equal(t, heads, f.target.Tree().Heads())
		})
	}
}

func TestNativeConditionalPropertyNoopRejectsABAAndFutureSequence(t *testing.T) {
	ctx := context.Background()
	f := newDefinitionFixture(t)
	_, err := f.target.LocalWrite(ctx, crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", Records: []crdt.RecordChange{{Id: f.target.Id(), Ops: []crdt.Op{{Type: crdt.OpSet, Payload: anyenc.MustParseJson(`{"any.name":"A"}`)}}}}})
	require.NoError(t, err)
	initial := uint64(f.target.Controller().Get(ctx, "objects", f.target.Id()).GetInt(crdt.ApplySeqField))
	for _, name := range []string{"B", "A"} {
		_, err := f.target.LocalWrite(ctx, crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", Records: []crdt.RecordChange{{Id: f.target.Id(), Ops: []crdt.Op{{Type: crdt.OpSet, Payload: anyenc.MustParseJson(fmt.Sprintf(`{"any.name":%q}`, name))}}}}})
		require.NoError(t, err)
	}
	current := uint64(f.target.Controller().Get(ctx, "objects", f.target.Id()).GetInt(crdt.ApplySeqField))
	heads := append([]string(nil), f.target.Tree().Heads()...)
	calls := 0
	ch := definitionNoop(f, f.owner.Id())
	ch.NativeDefinitionValidation = func() error { calls++; return nil }
	for _, seq := range []uint64{initial, current + 1, 0} {
		_, err := f.target.LocalWriteIfObject(ctx, ch, seq)
		require.ErrorIs(t, err, crdt.ErrPreconditionFailed)
		require.Equal(t, heads, f.target.Tree().Heads())
	}
	require.Zero(t, calls)
}
