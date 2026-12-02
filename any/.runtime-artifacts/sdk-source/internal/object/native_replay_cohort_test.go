package object

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"path/filepath"
	"sort"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// All ordering/sequence witnesses come from the ORIGINAL signed native tree
// and Storage.AddAll. Only the cursor failure is injected; it delegates every
// yielded row, decryption and ordering decision to that real native iterator.
type replayCohortCursorFault struct {
	objecttree.ObjectTree
	err error
}

func (f *replayCohortCursorFault) IterateAfterAddSeq(ctx context.Context, from uint64,
	convert objecttree.ChangeConvertFunc, iterate objecttree.ChangeIterateFunc) error {
	err := f.ObjectTree.IterateAfterAddSeq(ctx, from, convert, func(ch *objecttree.Change) bool {
		iterate(ch)
		return false
	})
	if err != nil {
		return err
	}
	return f.err
}

// The receiver uses a new original projection DB, then CLOSES and REOPENS that
// SAME DB and native tree on demand. It never edits _meta or invents AddSeq.
// The origin fixture's original native DB and ACL stay alive; this is a native
// component owner reopen, not an OS-process or network acceptance claim.
type replayCohortReceiver struct {
	f    *activationNativeFixture
	path string
	db   anystore.DB
}

func newReplayCohortReceiver(t *testing.T, f *activationNativeFixture) *replayCohortReceiver {
	t.Helper()
	r := &replayCohortReceiver{f: f, path: filepath.Join(t.TempDir(), "cohort-projection.db")}
	r.open(t)
	t.Cleanup(func() {
		require.NoError(t, f.obj.Close())
		require.NoError(t, r.db.Close())
	})
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	return r
}

func (r *replayCohortReceiver) open(t *testing.T) {
	t.Helper()
	f := r.f
	spaceID, objectID := f.obj.spaceId, f.obj.Id()
	specs := f.obj.plaintextSpecs
	require.NoError(t, f.obj.Close())
	if r.db != nil {
		require.NoError(t, r.db.Close())
	}
	db, err := anystore.Open(f.ctx, r.path, &anystore.Config{ReadConcurrency: 1, CacheSize: 32,
		Durability: anystore.DurabilityConfig{FlushMode: anystore.FlushModeCheckpointFull}})
	require.NoError(t, err)
	r.db = db
	ctrl, err := crdt.NewController(f.ctx, objectID, db, crdt.HandlerReg{
		Name: "editor_blocks", Version: 1, Handler: activationNativeEditor{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	ctrl.SetSpaceId(spaceID)
	// This fixture DB has exactly one object and no read-state table. Seed
	// the ORIGINAL allocator from that object's actually loaded durable stamp.
	persistedApplySeq := ctrl.StructuralProjectionPosition().ApplySeq
	allocator := crdt.NewApplySeqAllocator(func(context.Context) (uint64, error) { return persistedApplySeq, nil })
	require.NoError(t, allocator.Seed(f.ctx))
	ctrl.SetApplySeqAllocator(allocator)
	tree, err := commitguard.Builder(nil)(f.storage, f.acl)
	require.NoError(t, err)
	tree.SetDeferredUpdater(true)
	f.obj, err = New(Config{SpaceId: spaceID, Controller: ctrl, SignKey: f.writer, PlaintextSpecs: specs},
		func(updatelistener.UpdateListener) (objecttree.ObjectTree, error) { return tree, nil })
	require.NoError(t, err)
}

func (r *replayCohortReceiver) persistedFloor(t *testing.T) uint64 {
	t.Helper()
	coll, err := r.db.OpenCollection(r.f.ctx, crdt.MetaCollectionName)
	require.NoError(t, err)
	seq, _, _, err := crdt.LoadMeta(r.f.ctx, coll, r.f.obj.Id())
	require.NoError(t, err)
	return seq
}

func replayCohortQuoteSiblings(t *testing.T, f *activationNativeFixture, epoch string) []*treechangeproto.RawTreeChangeWithId {
	t.Helper()
	input := torahNativeCaptureInput(t, f, epoch, "same-cohort-original-operation")
	group := torahNativeCapture(t, f, input)
	raw := []*treechangeproto.RawTreeChangeWithId{
		torahNativeSign(t, f, group, group.Baseline.NativeParents, 1_800_000_001),
		torahNativeSign(t, f, group, group.Baseline.NativeParents, 1_800_000_002),
	}
	require.NotEqual(t, raw[0].Id, raw[1].Id)
	// Original Tree.attach orders siblings by their actual CID. The test then
	// independently asserts the stored OrderIds; this sort assigns no version.
	sort.Slice(raw, func(i, j int) bool { return raw[i].Id < raw[j].Id })
	return raw
}

func replayCohortStored(t *testing.T, f *activationNativeFixture,
	raw *treechangeproto.RawTreeChangeWithId) objecttree.StorageChange {
	t.Helper()
	stored, err := f.obj.Tree().Storage().Get(f.ctx, raw.Id)
	require.NoError(t, err)
	require.Equal(t, raw.RawChange, stored.RawChange)
	require.NotEmpty(t, stored.OrderId)
	require.NotZero(t, stored.AddSeq)
	return stored
}

func replayCohortAssertQuote(t *testing.T, f *activationNativeFixture, epoch string,
	raw []*treechangeproto.RawTreeChangeWithId) {
	t.Helper()
	view := torahNativeRead(t, f, epoch)
	require.Len(t, view.Effects, 2)
	require.Len(t, view.Editor.Blocks, 2)
	accepted, duplicate := 0, 0
	for _, effect := range view.Effects {
		switch effect.CurrentOutcome.Status {
		case structural.Applied:
			accepted++
		case structural.Conflict:
			require.Equal(t, structural.TorahQuoteDuplicate, effect.CurrentOutcome.Code)
			duplicate++
		default:
			t.Fatal("unexpected original quote outcome")
		}
	}
	require.Equal(t, 1, accepted)
	require.Equal(t, 1, duplicate)
	for _, value := range raw {
		_ = replayCohortStored(t, f, value)
	}
}

func TestNativeReplayCohortsKeepProtectedSiblingsAndReversedInsertion(t *testing.T) {
	for _, shared := range []bool{false, true} {
		t.Run(fmt.Sprintf("shared-addall-%t", shared), func(t *testing.T) {
			f := newTorahQuoteNativeFixture(t)
			epoch := torahNativeEpoch(t, f, t.Name())
			r := newReplayCohortReceiver(t, f)
			before := f.obj.ctrl.MaxAddSeq()
			raw := replayCohortQuoteSiblings(t, f, epoch)
			if shared {
				torahNativeIngest(t, f, raw[1], raw[0])
			} else {
				// Later native order arrives first; the later insertion is NOT
				// the later native version. No ColdRestore occurs between them.
				torahNativeIngest(t, f, raw[1])
				torahNativeIngest(t, f, raw[0])
			}
			low, high := replayCohortStored(t, f, raw[0]), replayCohortStored(t, f, raw[1])
			require.Less(t, low.OrderId, high.OrderId)
			require.Greater(t, low.AddSeq, before)
			if shared {
				require.Equal(t, low.AddSeq, high.AddSeq)
			} else {
				require.Greater(t, low.AddSeq, high.AddSeq, "actual insertion sequence reverses the native OrderId order")
			}
			appends := f.storage.appends
			require.NoError(t, f.obj.ColdRestore(f.ctx))
			require.Equal(t, low.AddSeq, f.obj.ctrl.MaxAddSeq())
			require.Equal(t, low.AddSeq, r.persistedFloor(t))
			replayCohortAssertQuote(t, f, epoch, raw)
			beforeReopen := torahNativeSharedRead(t, torahNativeRead(t, f, epoch))
			r.open(t)
			require.Equal(t, low.AddSeq, f.obj.ctrl.MaxAddSeq(), "the original persisted completed floor survives reopening")
			require.NoError(t, f.obj.ColdRestore(f.ctx))
			require.Equal(t, beforeReopen, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
			require.Equal(t, appends, f.storage.appends)
		})
	}
}

func replayCohortEncryptedSign(t *testing.T, f *activationNativeFixture, text string,
	parents []string, timestamp int64) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	body, err := NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{Type: crdt.OpSet,
			Path: []string{"text"}, Payload: (&anyenc.Arena{}).NewString(text)}}}}})
	require.NoError(t, err)
	f.acl.RLock()
	state := f.acl.AclState()
	keyID, aclHead := state.CurrentReadKeyId(), f.acl.Head().Id
	key := state.Keys()[keyID].ReadKey
	keyBytes, err := key.Raw()
	f.acl.RUnlock()
	require.NoError(t, err)
	derived, err := crypto.DeriveSymmetricKey(keyBytes, fmt.Sprintf(crypto.AnysyncTreePath, f.obj.Id()))
	require.NoError(t, err)
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.obj.Tree().Header()).Build(objecttree.BuilderContent{
		TreeHeadIds: append([]string(nil), parents...), AclHeadId: aclHead, SnapshotBaseId: f.obj.Id(),
		PrivKey: f.writer, ReadKey: derived, ReadKeyId: keyID, Content: body,
		Timestamp: timestamp, DataType: "editor_blocks"})
	require.NoError(t, err)
	native, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.obj.Tree().Header()).Unmarshall(raw, true)
	require.NoError(t, err)
	require.Equal(t, keyID, native.ReadKeyId)
	require.NotEmpty(t, native.ReadKeyId)
	require.False(t, bytes.Equal(body, native.Data), "ordinary native payload remains encrypted")
	return raw
}

func TestNativeReplayCohortsKeepEncryptedCausalBatchAndReadiness(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	r := newReplayCohortReceiver(t, f)
	parents := append([]string(nil), f.obj.Tree().Heads()...)
	parent := replayCohortEncryptedSign(t, f, "parent encrypted", parents, 1_800_000_011)
	child := replayCohortEncryptedSign(t, f, "child encrypted שלום", []string{parent.Id}, 1_800_000_012)
	before := f.obj.ctrl.MaxAddSeq()
	// Child FIRST in the supplied raw slice: ORIGINAL native attach/storage
	// resolves the actual parent-before-child order and one shared AddSeq.
	torahNativeIngest(t, f, child, parent)
	p, c := replayCohortStored(t, f, parent), replayCohortStored(t, f, child)
	require.Equal(t, p.AddSeq, c.AddSeq)
	require.Less(t, p.OrderId, c.OrderId)
	var gaps []bool
	f.obj.onGap = func(gap bool) {
		gaps = append(gaps, gap)
		if gap {
			require.ErrorIs(t, f.obj.GuardReadyLocked(f.ctx), ErrReplayInProgress)
		} else {
			require.NoError(t, f.obj.GuardReadyLocked(f.ctx))
		}
	}
	var seen []string
	f.obj.afterApply = func(ctx context.Context, obj *Object, change *crdt.Change, _ *crdt.ApplyResult) {
		seen = append(seen, change.ChangeId)
		require.True(t, obj.applyGap)
		require.Equal(t, before, obj.ctrl.MaxAddSeq())
		require.Equal(t, before, r.persistedFloor(t))
		require.ErrorIs(t, obj.GuardReadyLocked(ctx), ErrReplayInProgress)
	}
	finished := false
	f.obj.afterReplay = func(ctx context.Context, obj *Object) {
		finished = true
		require.False(t, obj.applyGap)
		require.Equal(t, c.AddSeq, obj.ctrl.MaxAddSeq())
		require.NoError(t, obj.GuardReadyLocked(ctx))
	}
	appends := f.storage.appends
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	require.True(t, finished)
	require.Equal(t, []bool{true, false}, gaps)
	require.Equal(t, []string{parent.Id, child.Id}, seen)
	require.Equal(t, "child encrypted שלום", string(f.obj.ctrl.Get(f.ctx, "editor_blocks", f.seedRecordID).GetStringBytes("text")))
	r.open(t)
	require.Equal(t, c.AddSeq, f.obj.ctrl.MaxAddSeq())
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	require.Equal(t, "child encrypted שלום", string(f.obj.ctrl.Get(f.ctx, "editor_blocks", f.seedRecordID).GetStringBytes("text")))
	require.Equal(t, appends, f.storage.appends)
}

func TestNativeReplayCohortsRetainIncompleteFloorAcrossNativeReopen(t *testing.T) {
	for _, mode := range []string{"ordinary-apply", "ordinary-cursor", "protected-cursor"} {
		t.Run(mode, func(t *testing.T) {
			var f *activationNativeFixture
			epoch := ""
			if mode == "protected-cursor" {
				f = newTorahQuoteNativeFixture(t)
				epoch = torahNativeEpoch(t, f, t.Name())
			} else {
				f = newActivationNativeFixture(t, true)
			}
			r := newReplayCohortReceiver(t, f)
			before := r.persistedFloor(t)
			var raw []*treechangeproto.RawTreeChangeWithId
			expectedText := ""
			if epoch != "" {
				raw = replayCohortQuoteSiblings(t, f, epoch)
			} else {
				parents := append([]string(nil), f.obj.Tree().Heads()...)
				raw = []*treechangeproto.RawTreeChangeWithId{
					replayCohortEncryptedSign(t, f, "first encrypted", parents, 1_800_000_021),
					replayCohortEncryptedSign(t, f, "second encrypted", parents, 1_800_000_022)}
				texts := map[string]string{raw[0].Id: "first encrypted", raw[1].Id: "second encrypted"}
				sort.Slice(raw, func(i, j int) bool { return raw[i].Id < raw[j].Id })
				expectedText = texts[raw[1].Id]
			}
			torahNativeIngest(t, f, raw[1], raw[0])
			first, second := replayCohortStored(t, f, raw[0]), replayCohortStored(t, f, raw[1])
			require.Equal(t, first.AddSeq, second.AddSeq)
			require.Less(t, first.OrderId, second.OrderId)
			failure := errors.New("fixture: interrupted native cohort")
			applied, notified := 0, false
			f.obj.afterApply = func(context.Context, *Object, *crdt.Change, *crdt.ApplyResult) { applied++ }
			f.obj.afterReplay = func(ctx context.Context, obj *Object) {
				notified = true
				require.True(t, obj.applyGap)
				require.ErrorIs(t, obj.GuardReadyLocked(ctx), ErrReplayInProgress)
			}
			if mode == "ordinary-apply" {
				f.obj.gate = func(_ context.Context, change *crdt.Change, _ []byte) (bool, error) {
					if change.ChangeId == raw[1].Id {
						return false, failure
					}
					return true, nil
				}
			} else {
				f.obj.tree = &replayCohortCursorFault{ObjectTree: f.obj.Tree(), err: failure}
			}
			appends := f.storage.appends
			require.ErrorIs(t, f.obj.ColdRestore(f.ctx), failure)
			require.True(t, f.obj.applyGap)
			require.Equal(t, before, f.obj.ctrl.MaxAddSeq())
			require.Equal(t, before, r.persistedFloor(t))
			if epoch == "" {
				require.Equal(t, 1, applied, "one real per-item transaction committed before the interruption")
				require.True(t, notified)
			} else {
				partial, err := f.obj.ctrl.ReadEditorLifecycleProjection(f.ctx)
				require.NoError(t, err)
				require.Equal(t, before, partial.MaxAddSeq)
				require.Zero(t, applied)
				require.False(t, notified, "protected replay creates no ordinary editor event")
			}
			// A new original Controller loads the durable floor, without a
			// test watermark reset. The omitted sibling remains eligible.
			r.open(t)
			require.Equal(t, before, f.obj.ctrl.MaxAddSeq())
			require.NoError(t, f.obj.ColdRestore(f.ctx))
			require.Equal(t, first.AddSeq, r.persistedFloor(t))
			if epoch != "" {
				replayCohortAssertQuote(t, f, epoch, raw)
			} else {
				// The actually stored later native OrderId wins; compare against
				// the exact original signed fixture text, never raw ciphertext.
				value := f.obj.ctrl.Get(f.ctx, "editor_blocks", f.seedRecordID)
				require.NotNil(t, value)
				require.Equal(t, expectedText, string(value.GetStringBytes("text")))
			}
			require.Equal(t, appends, f.storage.appends)
		})
	}
	t.Run("empty-cursor-error-notification", func(t *testing.T) {
		f := newActivationNativeFixture(t, true)
		r := newReplayCohortReceiver(t, f)
		before := r.persistedFloor(t)
		failure := errors.New("fixture: failed empty native cursor")
		f.obj.tree = &replayCohortCursorFault{ObjectTree: f.obj.Tree(), err: failure}
		notified := false
		f.obj.onGap = func(gap bool) {
			notified = true
			require.True(t, gap)
			require.ErrorIs(t, f.obj.GuardReadyLocked(f.ctx), ErrReplayInProgress)
		}
		require.ErrorIs(t, f.obj.ColdRestore(f.ctx), failure)
		require.True(t, notified)
		require.Equal(t, before, r.persistedFloor(t))
		r.open(t)
		require.NoError(t, f.obj.ColdRestore(f.ctx))
		require.False(t, f.obj.applyGap)
		require.Equal(t, before, r.persistedFloor(t))
	})
}
