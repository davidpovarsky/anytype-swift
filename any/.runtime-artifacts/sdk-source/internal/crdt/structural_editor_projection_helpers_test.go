package crdt

import (
	"context"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

// Reconstructed test-only closure for the retained editor replay controls.
// The restored aggregate source contains their references but not the earlier
// helper definitions. This uses the same real Controller/DB APIs and detached
// fixture records as structural_projection_test.go; it is not recovered source
// and does not provide native signatures, ACL authority or passing substitutes.
func editorRefreshOrdinary(t *testing.T, f *projectionFixture, id string, seq uint64) {
	t.Helper()
	if f == nil || f.controller == nil || f.db == nil {
		t.Fatal("missing original projection fixture")
	}
	ctx := context.Background()
	arena := &anyenc.Arena{}
	row := arena.NewObject()
	row.Set("text", arena.NewString("ordinary "+id))
	change := projectionChange(id, seq)
	change.Records = []RecordChange{{Id: "ordinary-row", Upsert: true, Ops: []Op{{Type: OpSet, Payload: row}}}}
	if err := f.controller.ApplyChange(ctx, change); err != nil {
		t.Fatal(err)
	}
	stored, err := f.controller.Lookup(ctx, structuralProjectionDataset, "ordinary-row")
	if err != nil || stored == nil || stored.GetString("text") != "ordinary "+id {
		t.Fatal("original ordinary replay did not persist its fixture row")
	}
	add, apply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
	position := f.controller.StructuralProjectionPosition()
	if err != nil || add != seq || position.AddSeq != seq || apply != position.ApplySeq {
		t.Fatal("original ordinary replay metadata disagrees with controller progress")
	}
}

// All transaction, collection, query and storage work delegates to the real
// any-store DB. The sole hook runs after the original head UpsertOne succeeds,
// inside the original outer transaction and after the original cell writes.
type editorRefreshFaultDB struct {
	anystore.DB
	atHead func()
}

type editorRefreshFaultCollection struct {
	anystore.Collection
	owner *editorRefreshFaultDB
}

func (db *editorRefreshFaultDB) Collection(ctx context.Context, name string, options ...anystore.CollectionOptions) (anystore.Collection, error) {
	collection, err := db.DB.Collection(ctx, name, options...)
	if err != nil {
		return nil, err
	}
	if name != editorLifecycleProjectionCollection("space", "object") {
		return collection, nil
	}
	return &editorRefreshFaultCollection{Collection: collection, owner: db}, nil
}

func (c *editorRefreshFaultCollection) UpsertOne(ctx context.Context, doc *anyenc.Value) error {
	if err := c.Collection.UpsertOne(ctx, doc); err != nil {
		return err
	}
	if doc != nil && doc.GetString("id") == "head" && c.owner.atHead != nil {
		c.owner.atHead()
	}
	return nil
}
