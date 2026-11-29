package object

import (
	"bytes"
	"errors"
	"fmt"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// These controls add actual signed/encrypted incoming native records. A
// concurrent ordinary sibling keeps the original root and every old ancestor
// attached, so the negative reaches the reserved v2 envelope gate rather than
// the earlier pruned-history refusal. No prepared local-write token, tree
// replacement, custom flusher, synthetic stored row or private authority is
// supplied. The inherited editor remains the explicit DefaultHandler clone;
// these are private Object controls, not ANY/Space/HTTP feature acceptance.
type editorSnapshotEnvelope struct {
	raw          *treechangeproto.RawTreeChangeWithId
	payload      []byte
	parents      []string
	snapshotBase string
	isSnapshot   bool
	dataType     string
}

func editorSnapshotOrdinaryPayload(t *testing.T, view *StructuralEditorProjectionRead) []byte {
	t.Helper()
	require.Len(t, view.Blocks, 1)
	value, err := (&anyenc.Parser{}).Parse(view.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	body, err := NewCodec().Encode(&crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: view.Blocks[0].ID, Upsert: true,
			Ops: []crdt.Op{{Type: crdt.OpSet, Payload: value}}}},
	})
	require.NoError(t, err)
	decoded, err := NewCodec().Decode(body)
	require.NoError(t, err)
	require.Equal(t, "editor_blocks", decoded.Dataset)
	require.Equal(t, "editor_blocks-v1", decoded.DataVersion)
	require.Len(t, decoded.Records, 1)
	require.Equal(t, view.Blocks[0].ID, decoded.Records[0].Id)
	require.False(t, decoded.Local)
	require.False(t, decoded.Injected)
	return body
}

// The caller holds the actual ObjectTree lock. Prepare both sibling records
// before appending either; native PrepareChange then chooses the same actual
// frontier, ACL record, current read key and original snapshot root.
func editorSnapshotPrepareLocked(t *testing.T, f *activationNativeFixture,
	body []byte, dataType string, snapshot bool) editorSnapshotEnvelope {
	t.Helper()
	tree := f.obj.Tree()
	parents := append([]string(nil), tree.Heads()...)
	base := tree.Root().Id
	raw, err := tree.PrepareChange(objecttree.SignableChangeContent{
		Data: body, Key: f.writer, IsSnapshot: snapshot,
		ShouldBeEncrypted: true, DataType: dataType, Timestamp: ts(0),
	})
	require.NoError(t, err)
	require.NotNil(t, raw)
	return editorSnapshotEnvelope{raw: raw, payload: bytes.Clone(body),
		parents: parents, snapshotBase: base, isSnapshot: snapshot, dataType: dataType}
}

// Use the same actual ACL read key and native per-tree derivation as the
// original tree/commitguard. No key bytes are printed or persisted by a test.
func editorSnapshotReadKeyLocked(t *testing.T, f *activationNativeFixture,
	change *objecttree.Change) crypto.SymKey {
	t.Helper()
	require.NotNil(t, change.Identity)
	f.acl.RLock()
	defer f.acl.RUnlock()
	state := f.acl.AclState()
	require.NotNil(t, state)
	permissions, err := state.PermissionsAtRecord(change.AclHeadId, change.Identity)
	require.NoError(t, err)
	require.True(t, permissions.CanWrite())
	key, found := state.Keys()[change.ReadKeyId]
	require.True(t, found)
	require.NotNil(t, key.ReadKey)
	keyBytes, err := key.ReadKey.Raw()
	require.NoError(t, err)
	derived, err := crypto.NewKeyDeriver(fmt.Sprintf(crypto.AnysyncTreePath, f.obj.Id())).DeriveKey(keyBytes)
	require.NoError(t, err)
	return derived
}

// PrepareChange always chooses the current tree root as SnapshotBaseId. This
// control therefore uses the real public BuilderContent API to build G against
// the valid new ordinary snapshot S, without altering any raw signature/CID or
// changing the native tree's attached map. S is included in the same batch.
func editorSnapshotAfterSnapshotLocked(t *testing.T, f *activationNativeFixture,
	snapshot editorSnapshotEnvelope, body []byte) editorSnapshotEnvelope {
	t.Helper()
	tree := f.obj.Tree()
	decoded, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).
		Unmarshall(snapshot.raw, true)
	require.NoError(t, err)
	require.True(t, decoded.IsSnapshot)
	require.Equal(t, "editor_blocks", decoded.DataType)
	require.Equal(t, tree.Id(), decoded.SnapshotId)
	require.True(t, decoded.Identity.Equals(f.writer.GetPublic()))
	key := editorSnapshotReadKeyLocked(t, f, decoded)
	parents := []string{snapshot.raw.Id}
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).
		Build(objecttree.BuilderContent{
			TreeHeadIds: parents, AclHeadId: decoded.AclHeadId,
			SnapshotBaseId: snapshot.raw.Id, ReadKeyId: decoded.ReadKeyId,
			IsSnapshot: false, PrivKey: f.writer, ReadKey: key, Content: body,
			Timestamp: decoded.Timestamp, DataType: structural.EditorLifecycleNativeDataType,
		})
	require.NoError(t, err)
	require.NotNil(t, raw)
	return editorSnapshotEnvelope{raw: raw, payload: bytes.Clone(body),
		parents: parents, snapshotBase: snapshot.raw.Id,
		isSnapshot: false, dataType: structural.EditorLifecycleNativeDataType}
}

// Independently verify the real CID/signature, inherited writer/ACL/read key,
// parent vector, snapshot condition and exact decrypted valid Codec body.
// When stored=true the same record must also be attached and retained with its
// exact raw bytes, nonempty native OrderId and matching stored parent vector.
func editorSnapshotWitnessLocked(t *testing.T, f *activationNativeFixture,
	expected editorSnapshotEnvelope, stored bool) {
	t.Helper()
	tree := f.obj.Tree()
	limits := DefaultStructuralHistoryLimits()
	require.NotEmpty(t, expected.raw.Id)
	require.LessOrEqual(t, len(expected.raw.RawChange), limits.RawChangeBytes)
	decoded, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).
		Unmarshall(expected.raw, true)
	require.NoError(t, err, "a real native signature and CID must verify before the negative")
	require.Equal(t, expected.raw.Id, decoded.Id)
	require.False(t, decoded.IsDerived)
	require.NotEmpty(t, decoded.Signature)
	require.NotNil(t, decoded.Identity)
	require.True(t, decoded.Identity.Equals(f.writer.GetPublic()))
	require.Equal(t, expected.parents, decoded.PreviousIds)
	require.Equal(t, expected.snapshotBase, decoded.SnapshotId)
	require.Equal(t, expected.isSnapshot, decoded.IsSnapshot)
	require.Equal(t, expected.dataType, decoded.DataType)
	require.NotEmpty(t, decoded.ReadKeyId)
	require.Greater(t, decoded.Timestamp, int64(0))
	require.NotEqual(t, expected.payload, decoded.Data, "the retained body must actually be encrypted")
	key := editorSnapshotReadKeyLocked(t, f, decoded)
	plain, err := key.Decrypt(decoded.Data)
	require.NoError(t, err)
	require.True(t, bytes.Equal(expected.payload, plain))
	_, err = structuralHistoryPayloadCharge(plain, limits.RawChangeBytes)
	require.NoError(t, err)
	change, err := NewCodec().Decode(plain)
	require.NoError(t, err)
	require.Equal(t, "editor_blocks", change.Dataset)
	require.False(t, change.Local)
	require.False(t, change.Injected)
	if expected.dataType == structural.EditorLifecycleNativeDataType {
		require.Equal(t, structural.EditorLifecycleDataVersion, change.DataVersion)
	} else {
		require.Equal(t, "editor_blocks-v1", change.DataVersion)
	}
	if !stored {
		return
	}
	attached, err := tree.GetChange(expected.raw.Id)
	require.NoError(t, err)
	require.True(t, sameStructuralEnvelope(decoded, attached))
	row, err := tree.Storage().Get(f.ctx, expected.raw.Id)
	require.NoError(t, err)
	require.Equal(t, expected.raw.Id, row.Id)
	require.True(t, bytes.Equal(expected.raw.RawChange, row.RawChange))
	require.NotEmpty(t, row.OrderId)
	require.Equal(t, decoded.PreviousIds, row.PrevIds)
}

// A successful native incoming batch is required before capture is tested.
// The exact complete old capture is joined again after native reduction: root,
// activation/epoch and every original ancestor remain attached and stored.
func editorSnapshotRetainedLocked(t *testing.T, f *activationNativeFixture,
	before StructuralHistorySnapshot, added []editorSnapshotEnvelope, heads []string) {
	t.Helper()
	tree := f.obj.Tree()
	require.True(t, f.obj.structuralReplayOwnsTreeLocked(tree))
	require.False(t, f.obj.closed)
	require.False(t, f.obj.deleted)
	require.Nil(t, f.obj.plaintextSpecFor(tree))
	require.True(t, f.obj.ctrl.HasDataset("editor_blocks"))
	require.False(t, f.obj.ctrl.IsShared("editor_blocks"))
	require.False(t, f.obj.ctrl.IsKeyed("editor_blocks"))
	require.Equal(t, before.Scope.SpaceID, f.obj.spaceId)
	require.Equal(t, before.Scope.ObjectID, tree.Id())
	require.Equal(t, tree.Id(), tree.Root().Id, "the original root must not be pruned")
	require.Equal(t, tree.Id(), tree.Header().Id)
	require.Equal(t, tree.Id(), tree.Storage().Id())
	require.True(t, structuralHistorySameSet(heads, tree.Heads()))
	storedHeads, err := tree.Storage().Heads(f.ctx)
	require.NoError(t, err)
	require.True(t, structuralHistorySameSet(heads, storedHeads))
	require.Len(t, heads, 2)
	require.Equal(t, len(before.Records)+len(added), tree.Len())
	seen := make(map[string]bool)
	total := 0
	for _, original := range before.Records {
		require.False(t, seen[original.Node.ChangeID])
		seen[original.Node.ChangeID] = true
		total += len(original.Raw)
		attached, err := tree.GetChange(original.Node.ChangeID)
		require.NoError(t, err, "the negative must not stop at missing original ancestry")
		require.NotNil(t, attached)
		row, err := tree.Storage().Get(f.ctx, original.Node.ChangeID)
		require.NoError(t, err)
		require.Equal(t, original.Node.ChangeID, row.Id)
		require.True(t, bytes.Equal(original.Raw, row.RawChange))
		decoded, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).
			Unmarshall(row.RawTreeChangeWithId(), true)
		require.NoError(t, err)
		require.True(t, sameStructuralEnvelope(decoded, attached))
		if original.Root {
			require.Equal(t, tree.Id(), original.Node.ChangeID)
			require.True(t, bytes.Equal(original.Raw, tree.Header().RawChange))
		} else {
			require.NotEmpty(t, row.OrderId)
			require.Equal(t, original.Node.Parents, row.PrevIds)
			require.Equal(t, original.Node.Parents, decoded.PreviousIds)
		}
	}
	require.True(t, seen[tree.Id()])
	require.True(t, seen[before.Activation])
	for _, next := range added {
		require.False(t, seen[next.raw.Id])
		seen[next.raw.Id] = true
		total += len(next.raw.RawChange) + len(next.payload)
		editorSnapshotWitnessLocked(t, f, next, true)
	}
	require.Less(t, total, DefaultStructuralHistoryLimits().TotalBytes)
	for _, next := range added {
		for _, parent := range next.parents {
			require.True(t, seen[parent], "every new parent is in the exact retained closure")
		}
		require.True(t, seen[next.snapshotBase])
	}
}

func editorSnapshotPrivateProjection(t *testing.T, f *activationNativeFixture) *crdt.StructuralProjectionSnapshot {
	t.Helper()
	tree := f.obj.Tree()
	tree.Lock()
	defer tree.Unlock()
	stored, err := f.obj.Controller().ReadEditorLifecycleProjection(f.ctx)
	require.NoError(t, err)
	require.NotNil(t, stored)
	require.True(t, stored.Provisional, "stored DATA is not a current native view")
	return stored
}

// The no-mutation witnesses belong to the complete capture and the protected
// handler for ONE real stored rejected group. Public ColdRestore is deliberately
// tested separately: its unchanged ordinary replay can commit legitimate S/B
// changes before a later G refusal. It is not an atomic whole-history operation.
func editorSnapshotRefusals(t *testing.T, f *activationNativeFixture,
	request StructuralEditorEpochRequest, epochCID string,
	baseline StructuralHistorySnapshot, added []editorSnapshotEnvelope,
	heads []string, rejected editorSnapshotEnvelope) {
	t.Helper()
	position := f.obj.Controller().StructuralProjectionPosition()
	ordinary := editorEpochNativeRows(t, f)
	projection := editorSnapshotPrivateProjection(t, f)
	appends := f.storage.appends

	captured, err := f.obj.CaptureStructuralHistory(f.ctx, epochCID, request.HistoryLimits)
	require.ErrorIs(t, err, ErrStructuralHistory)
	require.False(t, errors.Is(err, ErrStructuralHistoryTruncated))
	require.False(t, errors.Is(err, ErrStructuralHistoryBound))
	require.Equal(t, StructuralHistorySnapshot{}, captured)
	require.Equal(t, position, f.obj.Controller().StructuralProjectionPosition())
	require.Equal(t, ordinary, editorEpochNativeRows(t, f))
	require.Equal(t, projection, editorSnapshotPrivateProjection(t, f))
	require.Equal(t, appends, f.storage.appends)

	func() {
		tree := f.obj.Tree()
		tree.Lock()
		defer tree.Unlock()
		editorSnapshotRetainedLocked(t, f, baseline, added, heads)
		stored, readErr := tree.Storage().Get(f.ctx, rejected.raw.Id)
		require.NoError(t, readErr)
		native, decodeErr := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).
			Unmarshall(stored.RawTreeChangeWithId(), true)
		require.NoError(t, decodeErr)
		key := editorSnapshotReadKeyLocked(t, f, native)
		plain, decryptErr := key.Decrypt(native.Data)
		require.NoError(t, decryptErr)
		require.True(t, bytes.Equal(rejected.payload, plain))

		// Independently establish that the decrypted v2 group itself is valid.
		// Only its signed snapshot shape/base is the intended negative.
		change, codecErr := NewCodec().Decode(plain)
		require.NoError(t, codecErr)
		change.SpaceId, change.ObjectId, change.ChangeId = f.obj.spaceId, tree.Id(), native.Id
		change.Creator, change.ACLHeadId = native.Identity.Account(), native.AclHeadId
		change.PrevIds = append([]string(nil), native.PreviousIds...)
		change.VersionId, change.AddSeq, change.Timestamp = crdt.VersionId(stored.OrderId), stored.AddSeq, native.Timestamp
		group, groupErr := structural.ValidateEditorLifecycleNativeChange(
			baseline.Scope, epochCID, native.DataType, change, request.Limits)
		require.NoError(t, groupErr)
		require.Equal(t, epochCID, group.Epoch)
		require.NotZero(t, stored.AddSeq)
		require.Greater(t, stored.AddSeq, position.AddSeq)
		item := &replayItem{
			changeId: native.Id, orderId: stored.OrderId, addSeq: stored.AddSeq,
			timestamp: native.Timestamp, dataType: native.DataType, raw: bytes.Clone(plain),
		}
		handled, replayErr := f.obj.replayStructuralEditorLocked(f.ctx, tree, item, nil)
		require.True(t, handled)
		require.ErrorIs(t, replayErr, ErrStructuralEditorReplay)
		require.ErrorIs(t, replayErr, ErrStructuralHistory)
		require.False(t, errors.Is(replayErr, ErrStructuralHistoryTruncated))
		require.Equal(t, position, f.obj.Controller().StructuralProjectionPosition())
	}()
	require.Equal(t, ordinary, editorEpochNativeRows(t, f))
	require.Equal(t, projection, editorSnapshotPrivateProjection(t, f))
	require.Equal(t, appends, f.storage.appends)

	// This reaches the actual native iterator/routing path too. Do not compare
	// the entire ordinary watermark or _ver state with the pre-replay value:
	// any valid earlier ordinary changes are allowed to catch up normally.
	err = f.obj.ColdRestore(f.ctx)
	require.ErrorIs(t, err, ErrStructuralEditorReplay)
	require.ErrorIs(t, err, ErrStructuralHistory)
	require.False(t, errors.Is(err, ErrStructuralHistoryTruncated))
	require.True(t, f.obj.applyGap)
	require.Equal(t, projection, editorSnapshotPrivateProjection(t, f),
		"no rejected protected group may publish a new private projection")
	view, readErr := f.obj.ReadStructuralEditorProjection(f.ctx, epochCID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.ErrorIs(t, readErr, ErrStructuralHistory)
	require.False(t, errors.Is(readErr, ErrStructuralHistoryTruncated))
	require.Nil(t, view, "a retained old provisional snapshot is not a certified current view")
	require.Equal(t, projection, editorSnapshotPrivateProjection(t, f))
	require.Equal(t, appends, f.storage.appends)
	func() {
		tree := f.obj.Tree()
		tree.Lock()
		defer tree.Unlock()
		editorSnapshotRetainedLocked(t, f, baseline, added, heads)
	}()
}

func TestStructuralEditorNativeSnapshotGroupEnvelopeIsRefused(t *testing.T) {
	f, request, epoch := editorGroupNativeFixture(t, "snapshot-shaped-v2-group")
	beforeView := editorEpochNativeRead(t, f, epoch.ChangeID)
	verified, data := editorGroupNativeData(t, f, epoch.ChangeID)
	row := structuralMaterializeRow(t, data.fold.Checked.Projection.Rows, f.seedRecordID)
	group := structural.Group{
		Epoch: epoch.ChangeID, Kind: structural.Edit,
		Guards: []structural.Guard{structuralMaterializeGuard(row)},
		Writes: []structural.Write{{ID: row.ID, Field: structuralMaterializeField(t, "text"),
			Present: true, Value: structuralMaterializeString(t, "snapshot group must not apply")}},
	}
	body := editorGroupNativePayload(t, verified.seed.cells.checkpoint.Scope, group)
	ordinaryBody := editorSnapshotOrdinaryPayload(t, beforeView)
	baseline, err := f.obj.CaptureStructuralHistory(f.ctx, epoch.ChangeID, request.HistoryLimits)
	require.NoError(t, err)
	require.NotEmpty(t, baseline.SHA256)
	var snapshot, sibling editorSnapshotEnvelope
	func() {
		tree := f.obj.Tree()
		tree.Lock()
		defer tree.Unlock()
		appends := f.storage.appends
		snapshot = editorSnapshotPrepareLocked(t, f, body, structural.EditorLifecycleNativeDataType, true)
		sibling = editorSnapshotPrepareLocked(t, f, ordinaryBody, "editor_blocks", false)
		require.NotEqual(t, snapshot.raw.Id, sibling.raw.Id)
		require.Equal(t, snapshot.parents, sibling.parents)
		require.Equal(t, tree.Id(), snapshot.snapshotBase)
		require.Equal(t, tree.Id(), sibling.snapshotBase)
		require.Equal(t, appends, f.storage.appends)
		require.True(t, structuralHistorySameSet(baseline.Frontier, tree.Heads()))
		editorSnapshotWitnessLocked(t, f, snapshot, false)
		editorSnapshotWitnessLocked(t, f, sibling, false)
		heads := []string{snapshot.raw.Id, sibling.raw.Id}
		// Plain fixture context deliberately takes the original incoming path:
		// no prepared local token is allowed to pre-refuse the snapshot.
		result, addErr := tree.AddRawChanges(f.ctx, objecttree.RawChangesPayload{
			NewHeads:   heads,
			RawChanges: []*treechangeproto.RawTreeChangeWithId{snapshot.raw, sibling.raw},
		})
		require.NoError(t, addErr, "actual native incoming admission must succeed")
		require.Len(t, result.Added, 2)
		require.True(t, structuralHistorySameSet(heads, result.Heads))
		require.Equal(t, appends+1, f.storage.appends)
		editorSnapshotRetainedLocked(t, f, baseline, []editorSnapshotEnvelope{snapshot, sibling}, heads)
	}()
	editorSnapshotRefusals(t, f, request, epoch.ChangeID, baseline,
		[]editorSnapshotEnvelope{snapshot, sibling},
		[]string{snapshot.raw.Id, sibling.raw.Id}, snapshot)
}

func TestStructuralEditorNativeGroupNonrootSnapshotBaseIsRefused(t *testing.T) {
	f, request, epoch := editorGroupNativeFixture(t, "nonroot-snapshot-base-v2-group")
	beforeView := editorEpochNativeRead(t, f, epoch.ChangeID)
	verified, data := editorGroupNativeData(t, f, epoch.ChangeID)
	row := structuralMaterializeRow(t, data.fold.Checked.Projection.Rows, f.seedRecordID)
	group := structural.Group{
		Epoch: epoch.ChangeID, Kind: structural.Edit,
		Guards: []structural.Guard{structuralMaterializeGuard(row)},
		Writes: []structural.Write{{ID: row.ID, Field: structuralMaterializeField(t, "text"),
			Present: true, Value: structuralMaterializeString(t, "nonroot group must not apply")}},
	}
	body := editorGroupNativePayload(t, verified.seed.cells.checkpoint.Scope, group)
	ordinaryBody := editorSnapshotOrdinaryPayload(t, beforeView)
	baseline, err := f.obj.CaptureStructuralHistory(f.ctx, epoch.ChangeID, request.HistoryLimits)
	require.NoError(t, err)
	require.NotEmpty(t, baseline.SHA256)
	var snapshot, sibling, rejected editorSnapshotEnvelope
	func() {
		tree := f.obj.Tree()
		tree.Lock()
		defer tree.Unlock()
		appends := f.storage.appends
		snapshot = editorSnapshotPrepareLocked(t, f, ordinaryBody, "editor_blocks", true)
		sibling = editorSnapshotPrepareLocked(t, f, ordinaryBody, "editor_blocks", false)
		rejected = editorSnapshotAfterSnapshotLocked(t, f, snapshot, body)
		require.NotEqual(t, snapshot.raw.Id, sibling.raw.Id)
		require.NotEqual(t, snapshot.raw.Id, rejected.raw.Id)
		require.False(t, rejected.isSnapshot)
		require.Equal(t, snapshot.raw.Id, rejected.snapshotBase)
		require.NotEqual(t, tree.Id(), rejected.snapshotBase)
		require.Equal(t, []string{snapshot.raw.Id}, rejected.parents)
		require.Equal(t, snapshot.parents, sibling.parents)
		require.Equal(t, appends, f.storage.appends)
		require.True(t, structuralHistorySameSet(baseline.Frontier, tree.Heads()))
		editorSnapshotWitnessLocked(t, f, snapshot, false)
		editorSnapshotWitnessLocked(t, f, sibling, false)
		editorSnapshotWitnessLocked(t, f, rejected, false)
		heads := []string{rejected.raw.Id, sibling.raw.Id}
		// S must be new in this exact batch. Otherwise snapshotNotInTree can
		// select a different rebuild path and prune the original root first.
		result, addErr := tree.AddRawChanges(f.ctx, objecttree.RawChangesPayload{
			NewHeads:   heads,
			RawChanges: []*treechangeproto.RawTreeChangeWithId{snapshot.raw, sibling.raw, rejected.raw},
		})
		require.NoError(t, addErr, "actual native incoming admission must succeed")
		require.Len(t, result.Added, 3)
		require.True(t, structuralHistorySameSet(heads, result.Heads))
		require.Equal(t, appends+1, f.storage.appends)
		editorSnapshotRetainedLocked(t, f, baseline,
			[]editorSnapshotEnvelope{snapshot, sibling, rejected}, heads)
	}()
	editorSnapshotRefusals(t, f, request, epoch.ChangeID, baseline,
		[]editorSnapshotEnvelope{snapshot, sibling, rejected},
		[]string{rejected.raw.Id, sibling.raw.Id}, rejected)
}
