package object

import (
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/stretchr/testify/require"
)

// Capture the actual signed native window under its original tree lock. Only
// the order in which the verifier visits this COMPLETE input slice is selected;
// every native CID, OrderId, AddSeq, raw body, parent and signature is unchanged.
// The fold still chooses its own original causal order.
func torahPrefixVerifyInOrder(t *testing.T, f *activationNativeFixture, epochCID string,
	order []string, verifyCtx context.Context) error {
	t.Helper()
	tree := f.obj.Tree()
	tree.Lock()
	defer tree.Unlock()
	verified, err := f.obj.verifyStructuralEditorEpochAtTreeLocked(f.ctx, tree, epochCID,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	byID := make(map[string]structural.NativeCausalNode, len(verified.nodes))
	for _, node := range verified.nodes {
		require.NotContains(t, byID, node.ChangeID)
		byID[node.ChangeID] = node
	}
	require.Len(t, order, len(byID))
	owned := *verified
	owned.nodes = make([]structural.NativeCausalNode, 0, len(order))
	for _, id := range order {
		node, ok := byID[id]
		require.True(t, ok, "the selected item must be from the exact original capture")
		owned.nodes = append(owned.nodes, node)
		delete(byID, id)
	}
	require.Empty(t, byID, "no signed input can be omitted or duplicated")
	return torahQuoteVerifyInputWindow(verifyCtx, &owned,
		crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits(), "")
}

func TestTorahQuotePrefixReuseStillChecksLosingCandidate(t *testing.T) {
	f := newTorahQuoteNativeFixture(t)
	epoch := torahNativeEpoch(t, f, t.Name())
	group := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, t.Name()+"-operation"))
	first := torahNativeSign(t, f, group, group.Baseline.NativeParents, 1_800_000_701)
	second := torahNativeSign(t, f, group, group.Baseline.NativeParents, 1_800_000_702)
	torahNativeIngest(t, f, second, first)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	before := torahNativeRead(t, f, epoch)
	require.Len(t, before.Effects, 2)
	require.NoError(t, torahPrefixVerifyInOrder(t, f, epoch,
		[]string{first.Id, second.Id}, f.ctx))

	// This carrier uses the SAME authenticated prefix and operation ID, but
	// its grammar-valid selection is impossible in that signed prefix. A
	// successful sibling/pure-prefix memo must never accept this losing intent.
	bad := torahNativeClone(t, group)
	bad.Baseline.Selection.StartUTF16 = 65536
	invalid := torahNativeSign(t, f, bad, bad.Baseline.NativeParents, 1_800_000_703)
	torahNativeIngest(t, f, invalid)
	appends := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	err := torahPrefixVerifyInOrder(t, f, epoch,
		[]string{first.Id, second.Id, invalid.Id}, f.ctx)
	require.ErrorIs(t, err, ErrTorahQuoteNative)
	require.Equal(t, appends, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
}

func TestTorahQuotePrefixReuseSeparatesFrontiersAndInvocations(t *testing.T) {
	f := newTorahQuoteNativeFixture(t)
	epoch := torahNativeEpoch(t, f, t.Name())
	initial := torahNativeRead(t, f, epoch)
	current := initial
	var layers [3][2]*treechangeproto.RawTreeChangeWithId
	for layer := range layers {
		label := []string{"first", "second", "third"}[layer]
		input := torahNativeCaptureInputFromRead(t, f, epoch, t.Name()+"-"+label, current.Editor)
		group := torahNativeCapture(t, f, input)
		for sibling := range layers[layer] {
			layers[layer][sibling] = torahNativeSign(t, f, group, group.Baseline.NativeParents,
				1_800_000_711+int64(layer*2+sibling))
		}
		torahNativeIngest(t, f, layers[layer][1], layers[layer][0])
		require.NoError(t, f.obj.ColdRestore(f.ctx))
		current = torahNativeRead(t, f, epoch)
		require.Len(t, current.Effects, (layer+1)*2)
		require.Len(t, current.Editor.Blocks, len(initial.Editor.Blocks)+layer+1)
	}
	// Three real distinct parent frontiers exceed the private two-entry memo.
	// Revisiting them requires correct recomputation after eviction; none may
	// borrow the other frontier's baseline, projection or accepted candidate.
	order := []string{layers[0][0].Id, layers[1][0].Id, layers[2][0].Id,
		layers[0][1].Id, layers[1][1].Id, layers[2][1].Id}
	shared := torahNativeSharedRead(t, current)
	appends := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	require.NoError(t, torahPrefixVerifyInOrder(t, f, epoch, order, f.ctx))
	otherOrder := []string{layers[0][1].Id, layers[1][1].Id, layers[2][1].Id,
		layers[0][0].Id, layers[1][0].Id, layers[2][0].Id}
	require.NoError(t, torahPrefixVerifyInOrder(t, f, epoch, otherOrder, f.ctx))
	cancelled, cancel := context.WithCancel(f.ctx)
	cancel()
	require.ErrorIs(t, torahPrefixVerifyInOrder(t, f, epoch, order, cancelled), context.Canceled)
	require.NoError(t, torahPrefixVerifyInOrder(t, f, epoch, order, f.ctx))
	require.Equal(t, shared, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
	require.Equal(t, appends, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
}
