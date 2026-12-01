package claims

import (
	"encoding/json"
	"errors"
	"fmt"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/stretchr/testify/require"
)

type objectSnapshotView struct {
	t           *testing.T
	rows        []*anyenc.Value
	object      *anyenc.Value
	blocks      map[string]*anyenc.Value
	lookupError error
	queries     int
}

func (v *objectSnapshotView) Lookup(objectID, dataset, id string) (*anyenc.Value, error) {
	if v.lookupError != nil {
		return nil, v.lookupError
	}
	if dataset == "objects" && id == v.object.GetString("id") && objectID == id {
		return v.object, nil
	}
	if dataset == "editor_blocks" && objectID == v.object.GetString("id") {
		return v.blocks[id], nil
	}
	return nil, nil
}
func (v *objectSnapshotView) Query(objectID, dataset string, filter any, limit int) ([]*anyenc.Value, error) {
	require.Equal(v.t, "native-carrier", objectID)
	require.Equal(v.t, Dataset, dataset)
	f, ok := filter.(map[string]any)
	require.True(v.t, ok, "no whole-space scan is allowed")
	require.Len(v.t, f, 1)
	key := ""
	value := ""
	for k, x := range f {
		key = k
		value = x.(string)
	}
	require.Contains(v.t, []string{"targetObjectId", "logicalKey"}, key)
	v.queries++
	result := []*anyenc.Value{}
	for _, row := range v.rows {
		if row.GetString(key) == value {
			result = append(result, row)
			if len(result) == limit {
				break
			}
		}
	}
	return result, nil
}
func (v *objectSnapshotView) SpaceObjects(filter any, limit int) ([]*anyenc.Value, error) {
	return []*anyenc.Value{v.object}, nil
}
func (v *objectSnapshotView) CanWrite() bool { return true }
func (v *objectSnapshotView) ReadStamp() handler.NativeReadStamp {
	return handler.NativeReadStamp{ACLHeadID: "fixture-acl", StoreGeneration: "fixture-generation", TreeHeads: map[string][]string{"native-carrier": {"head"}, "disposable-document": {"head"}}}
}

func storedFixtureClaim(t *testing.T, c Claim) *anyenc.Value {
	t.Helper()
	raw, err := json.Marshal(EncodeRecord(c))
	require.NoError(t, err)
	row, err := anyenc.ParseJson(string(raw))
	require.NoError(t, err)
	a := &anyenc.Arena{}
	row.Set("id", a.NewString(c.RecordID()))
	row.Set("creator", a.NewString(c.Operation.AuthorID))
	row.Set("nativeChangeId", a.NewString("signed-fixture-change"))
	row.Set("nativeACLHeadId", a.NewString("signed-fixture-acl"))
	return row
}
func newObjectSnapshotView(t *testing.T, claims []Claim) *objectSnapshotView {
	t.Helper()
	row, err := anyenc.ParseJson(`{"id":"disposable-document","spaceId":"disposable-space","any":{"type":"page"},"_applySeq":1}`)
	require.NoError(t, err)
	v := &objectSnapshotView{t: t, object: row, blocks: map[string]*anyenc.Value{}}
	for _, claim := range claims {
		v.rows = append(v.rows, storedFixtureClaim(t, claim))
	}
	return v
}

func TestObjectSnapshotGlobalCollisionClosureMatchesWorkspaceProjection(t *testing.T) {
	oldOp := fixtureOperation(1, "old")
	oldOp.Target.BlockID = ""
	old := fixtureClaim(t, oldOp)
	removeOp := oldOp
	removeOp.OperationID = fmt.Sprintf("%032x", 2)
	removeOp.Kind = Remove
	removeOp.Source = Source{}
	removeOp.Payload = nil
	removeOp.Observed = []string{old.ID}
	remove := fixtureClaim(t, removeOp)
	foreignOldOp := fixtureOperation(30, "foreign predecessor")
	foreignOldOp.Target = Target{ObjectID: "unrelated-document"}
	foreignOld := fixtureClaim(t, foreignOldOp)
	witnessOp := foreignOldOp
	witnessOp.OperationID = removeOp.OperationID
	witnessOp.Kind = Replace
	witnessOp.Payload = []byte("foreign collision witness")
	witnessOp.Observed = []string{foreignOld.ID}
	witness := fixtureClaim(t, witnessOp)
	block := fixtureClaim(t, fixtureOperation(3, "reachable block"))
	history := []Claim{old, remove, foreignOld, witness, block}
	view := newObjectSnapshotView(t, history)
	row, err := anyenc.ParseJson(`{"id":"stable-block","nav":{"parentId":""}}`)
	require.NoError(t, err)
	view.blocks["stable-block"] = row
	snapshot, err := objectSnapshotFromView(view, "disposable-space", "native-carrier", "disposable-document", 100, "")
	require.NoError(t, err)
	require.Equal(t, ObjectSnapshotScope, snapshot.Scope)
	require.True(t, snapshot.Complete)
	require.Len(t, snapshot.Records, 4)
	require.Equal(t, []string{"stable-block"}, snapshot.ReachableClaimBlockIDs)
	closure := []Claim{}
	for _, raw := range snapshot.Records {
		row, err := anyenc.ParseJson(string(raw))
		require.NoError(t, err)
		c, err := ClaimFromStored(row)
		require.NoError(t, err)
		require.NotEqual(t, foreignOld.ID, c.ID)
		closure = append(closure, c)
	}
	require.Equal(t, Fold(oldOp.Target, history), Fold(oldOp.Target, closure), "quarantined witness predecessors do not alter requested target state")
	require.Equal(t, Fold(block.Operation.Target, history), Fold(block.Operation.Target, closure))
	require.Equal(t, []Claim{old}, Fold(oldOp.Target, closure).Live, "collision must not suppress original claim")
}

func TestObjectSnapshotBoundIncludesGlobalWitnessesAndNeverReturnsPartial(t *testing.T) {
	a := fixtureOperation(1, "seed")
	a.Target.BlockID = ""
	b := a
	b.Target.ObjectID = "foreign"
	b.Payload = []byte("witness")
	view := newObjectSnapshotView(t, []Claim{fixtureClaim(t, a), fixtureClaim(t, b)})
	snapshot, err := objectSnapshotFromView(view, a.SpaceID, "native-carrier", a.Target.ObjectID, 1, "")
	require.ErrorIs(t, err, ErrReadLimit)
	require.Nil(t, snapshot)
}

func TestObjectSnapshotRetainsOrphanHistoryButFiltersNativeReachability(t *testing.T) {
	claim := fixtureClaim(t, fixtureOperation(1, "orphan history"))
	view := newObjectSnapshotView(t, []Claim{claim})
	orphan, err := anyenc.ParseJson(`{"id":"stable-block","nav":{"parentId":"missing-parent"}}`)
	require.NoError(t, err)
	view.blocks["stable-block"] = orphan
	snapshot, err := objectSnapshotFromView(view, "disposable-space", "native-carrier", "disposable-document", 100, "")
	require.NoError(t, err)
	require.Len(t, snapshot.Records, 1)
	require.Empty(t, snapshot.ReachableClaimBlockIDs)
	parent, err := anyenc.ParseJson(`{"id":"missing-parent","nav":{"parentId":""}}`)
	require.NoError(t, err)
	view.blocks["missing-parent"] = parent
	view.object.Set("_applySeq", (&anyenc.Arena{}).NewNumberInt(2))
	next, err := objectSnapshotFromView(view, "disposable-space", "native-carrier", "disposable-document", 100, snapshot.Readiness.Generation)
	require.NoError(t, err)
	require.NotNil(t, next)
	require.Equal(t, []string{"stable-block"}, next.ReachableClaimBlockIDs)
	require.NotEqual(t, snapshot.Readiness.Generation, next.Readiness.Generation)
	view.lookupError = errors.New("projection unavailable")
	broken, err := objectSnapshotFromView(view, "disposable-space", "native-carrier", "disposable-document", 100, "")
	require.ErrorIs(t, err, view.lookupError)
	require.Nil(t, broken)
}

func TestObjectSnapshotChecksEligibilityBeforeGenerationShortcut(t *testing.T) {
	op := fixtureOperation(1, "seed")
	op.Target.BlockID = ""
	view := newObjectSnapshotView(t, []Claim{fixtureClaim(t, op)})
	first, err := objectSnapshotFromView(view, op.SpaceID, "native-carrier", op.Target.ObjectID, 100, "")
	require.NoError(t, err)
	same, err := objectSnapshotFromView(view, op.SpaceID, "native-carrier", op.Target.ObjectID, 100, first.Readiness.Generation)
	require.NoError(t, err)
	require.Nil(t, same)
	view.object.Set("_deletedAt", (&anyenc.Arena{}).NewNumberInt(1))
	denied, err := objectSnapshotFromView(view, op.SpaceID, "native-carrier", op.Target.ObjectID, 100, first.Readiness.Generation)
	require.Error(t, err)
	require.Nil(t, denied)
}
