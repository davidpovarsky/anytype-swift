package object

import (
	"bytes"
	"context"
	"errors"
	"path/filepath"
	"sort"
	"testing"
	"time"

	projectionStore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// These focused cases use real original signed native storage, ACL and source
// bootstrap/projection envelopes. Control manifests use the original closed
// codecs as DATA. They do not claim that an original prepared structural
// activation, whole-window editor fold or UI projection has accepted a seed.
// In particular a mode observation is never that acceptance or a source ACK.
func sourceStructuralFixture(t *testing.T) (*sourceReadFixture, []*treechangeproto.RawTreeChangeWithId) {
	t.Helper()
	f := newSourceReadFixture(t)
	pair := f.pair(t, f.input, f.owner)
	f.ingest(t, pair...)
	ctx := context.Background()
	db, err := projectionStore.Open(ctx, filepath.Join(t.TempDir(), "source-projection.db"),
		&projectionStore.Config{ReadConcurrency: 1, CacheSize: 32})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	ctrl, err := crdt.NewController(ctx, f.object.Id(), db,
		crdt.HandlerReg{Name: "objects", Version: 1, Handler: crdt.DefaultHandler{}, Schema: schema.Dataset{Dynamic: true}},
		crdt.HandlerReg{Name: "editor_blocks", Version: 1, Handler: activationNativeEditor{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, ctrl.CloseOwnedCollections()) })
	ctrl.SetSpaceId(f.identity.Scope.SpaceID)
	ctrl.SetApplySeqAllocator(crdt.NewApplySeqAllocator(nil))
	f.object.ctrl, f.object.codec = ctrl, NewCodec()
	f.object.plaintextSpecs = map[string]PlaintextSpec{
		managedsource.ChangeType: {Datasets: map[string]struct{}{
			"objects": {}, "editor_blocks": {}, commitguard.ManagedAssetDataset: {},
		}},
	}
	f.object.tree.Lock()
	err = f.object.replayLocked(ctx, f.object.tree)
	f.object.tree.Unlock()
	require.NoError(t, err)
	return f, pair
}

func sourceStructuralSigned(t *testing.T, f *sourceReadFixture, dataType string,
	payload []byte, parents []string, signer crypto.PrivKey) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	acl := f.object.tree.AclList()
	acl.RLock()
	head := acl.Head().Id
	acl.RUnlock()
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.object.tree.Header()).Build(objecttree.BuilderContent{
		TreeHeadIds: parents, AclHeadId: head, SnapshotBaseId: f.object.Id(), PrivKey: signer,
		Content: payload, DataType: dataType, Timestamp: time.Now().Unix(), Unencrypted: true})
	require.NoError(t, err)
	return raw
}

func sourceStructuralSeed(t *testing.T, f *sourceReadFixture,
	parents, covered []string, change func(*structuralActivationManifest)) (*treechangeproto.RawTreeChangeWithId, structuralActivationManifest) {
	t.Helper()
	manifest := structuralActivationManifest{
		Contract: StructuralActivationRecordContract, SeedContract: StructuralLegacySeedContract,
		AccountID:     f.identity.Scope.AccountID,
		Scope:         structural.Scope{SpaceID: f.identity.Scope.SpaceID, ObjectID: f.object.Id(), Dataset: "editor_blocks"},
		OperationID:   migrationintent.Digest([]byte(uuid.NewString())),
		NativeParents: append([]string(nil), parents...), CoveredInputIDs: append([]string(nil), covered...),
	}
	if change != nil {
		change(&manifest)
	}
	sort.Strings(manifest.NativeParents)
	sort.Strings(manifest.CoveredInputIDs)
	var err error
	manifest.SeedSHA256, err = structuralActivationStableSeed(manifest)
	require.NoError(t, err)
	payload, err := structuralActivationEncode(manifest)
	require.NoError(t, err)
	_, err = structuralActivationParsePayload(payload)
	require.NoError(t, err, "the original canonical manifest grammar must be reached")
	return sourceStructuralSigned(t, f, migrationintent.StructuralActivationDataset, payload, parents, f.owner), manifest
}

func sourceStructuralEpoch(t *testing.T, f *sourceReadFixture, seedID, seedHash string,
	parents []string, change func(*structuralEditorEpochManifest)) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	manifest := structuralEditorEpochManifest{
		Contract: StructuralEditorEpochContract, Grammar: structural.EditorLifecycleDataVersion,
		AccountID:         f.identity.Scope.AccountID,
		Scope:             structural.Scope{SpaceID: f.identity.Scope.SpaceID, ObjectID: f.object.Id(), Dataset: "editor_blocks"},
		OperationID:       migrationintent.Digest([]byte(uuid.NewString())),
		SeedActivationCID: seedID, SeedSHA256: seedHash,
		SeedCheckpointSHA256: migrationintent.Digest([]byte("DATA-only checkpoint comparison; not fold acceptance")),
		NativeParents:        append([]string(nil), parents...),
	}
	if change != nil {
		change(&manifest)
	}
	sort.Strings(manifest.NativeParents)
	payload, err := structuralEditorEpochEncode(manifest)
	require.NoError(t, err)
	return sourceStructuralSigned(t, f, structural.EditorEpochNativeDataType, payload, parents, f.owner)
}

func sourceStructuralGroup(t *testing.T, f *sourceReadFixture, epochID, projectionCID string,
	parents []string) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	scope := structural.Scope{SpaceID: f.identity.Scope.SpaceID, ObjectID: f.object.Id(), Dataset: "editor_blocks"}
	group := structural.Group{Epoch: epochID, Kind: structural.Edit,
		Guards: []structural.Guard{{ID: f.identity.ProjectionID, StateWriter: projectionCID,
			Fields: []structural.ExpectedField{{Name: "text", Writer: projectionCID, Present: true, Value: []byte("prior DATA")}}}},
		Writes: []structural.Write{{ID: f.identity.ProjectionID, Field: "text", Present: true, Value: []byte("next DATA")}}}
	records, err := structural.EncodeEditorLifecycleRecords(scope, group, structural.DefaultLimits())
	require.NoError(t, err)
	payload, err := NewCodec().Encode(&crdt.Change{Dataset: scope.Dataset,
		DataVersion: structural.EditorLifecycleDataVersion, Records: records})
	require.NoError(t, err)
	return sourceStructuralSigned(t, f, structural.EditorLifecycleNativeDataType, payload, parents, f.owner)
}

func TestManagedSourceStructuralSignedControlsPreserveIdentityAndHistoricalReceipt(t *testing.T) {
	f, pair := sourceStructuralFixture(t)
	ctx := context.Background()
	originalSourceRaw := bytes.Clone(pair[1].RawChange)
	before, err := f.object.CaptureManagedSource(ctx, f.identity)
	require.NoError(t, err)
	require.True(t, sourceProjectionEditable(before), "actual original source rows must exist before controls")
	seed, manifest := sourceStructuralSeed(t, f, []string{pair[1].Id}, []string{f.object.Id(), pair[0].Id, pair[1].Id}, nil)
	f.ingest(t, seed)
	epoch := sourceStructuralEpoch(t, f, seed.Id, manifest.SeedSHA256, []string{seed.Id}, nil)
	f.ingest(t, epoch)
	group := sourceStructuralGroup(t, f, epoch.Id, pair[1].Id, []string{epoch.Id})
	f.ingest(t, group)

	full, err := f.object.CaptureManagedSource(ctx, f.identity)
	require.NoError(t, err)
	require.True(t, full.HasBootstrap && full.HasStructuralControls)
	require.Equal(t, epoch.Id, full.StructuralEpochCID)
	require.Equal(t, before.Identity, full.Identity)
	require.Equal(t, before.ObjectID, full.ObjectID)
	require.Equal(t, f.input.Paragraph, full.Projection.GetString("text"), "legacy row is deliberately unchanged")
	require.False(t, sourceProjectionEditable(full), "untouched legacy row is not current structural editor content")
	binding, err := managedsource.NewBinding(f.identity, f.input)
	require.NoError(t, err)
	historical, found, err := full.FindOperation(binding)
	require.NoError(t, err)
	require.True(t, found)
	require.Equal(t, pair[1].Id, historical.ChangeID)
	require.Equal(t, binding.Fingerprint, historical.Fingerprint)
	storedSource, err := f.object.tree.Storage().Get(ctx, pair[1].Id)
	require.NoError(t, err)
	require.Equal(t, originalSourceRaw, storedSource.RawChange, "original signed recovery envelope is unchanged")

	f.object.tree.Lock()
	reconciled, found, err := f.object.reconcileManagedSourceLocked(ctx,
		&managedSourceOperation{entry: &managedsource.Prepared{Binding: binding, Stage: "projection"}})
	f.object.tree.Unlock()
	require.NoError(t, err)
	require.True(t, found)
	require.Equal(t, pair[1].Id, reconciled.ChangeId, "only the original signed source operation is recovered")

	observation, err := f.object.ObserveManagedSourceEditorMode(ctx)
	require.NoError(t, err)
	require.Equal(t, space.ManagedDocumentEditorModeContract, observation.Contract)
	require.Equal(t, space.ManagedDocumentEditorModeStructuralRequired, observation.Mode)
	require.Equal(t, full.ObjectID, observation.ObjectID)
	require.Equal(t, full.Identity.Scope.SpaceID, observation.SpaceID)
	require.True(t, observation.HasStructuralControls && observation.CurrentReaderCheckedAtObservation)
	require.Equal(t, []string{group.Id}, observation.NativeFrontier)
	stream, err := f.read(ctx, nil)
	require.NoError(t, err)
	require.True(t, stream.IdentityOnly && stream.HasBootstrap && stream.HasStructuralControls)
	require.Equal(t, epoch.Id, stream.StructuralEpochCID)
	require.Equal(t, full.Identity, stream.Identity)
	require.Nil(t, stream.Projection)
	require.Equal(t, pair[1].Id, stream.Commits[0].ChangeID)

	nativeHeads := append([]string(nil), f.object.tree.Heads()...)
	f.object.tree.Lock()
	_, err = f.object.managedSourceCapacityValidatorLocked(ctx, crdt.Change{Dataset: "editor_blocks"}, nil, nil)
	f.object.tree.Unlock()
	require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
	require.Equal(t, nativeHeads, f.object.tree.Heads(), "refusal precedes signed append")

	_, nativeSeed, err := managedsource.VerifyEnvelope(f.object.tree.Header(), seed)
	require.NoError(t, err)
	require.NoError(t, ValidateManagedSourceNativePayload(f.identity.Scope.SpaceID, f.object.Id(), nativeSeed))
	require.Error(t, ValidateManagedSourcePayload(nativeSeed.Data, nativeSeed.DataType),
		"generic CRDT-only payload admission must not accept structural controls")
}

func TestManagedSourceStructuralControlLinkageRefusesIncompleteOrForeignProof(t *testing.T) {
	for _, mode := range []string{"no source bootstrap", "omitted source parent", "foreign signed control",
		"epoch without seed", "mismatched seed hash", "competing epochs", "group without epoch"} {
		t.Run(mode, func(t *testing.T) {
			f := newSourceReadFixture(t)
			ctx := context.Background()
			if mode == "no source bootstrap" {
				seed, _ := sourceStructuralSeed(t, f, []string{f.object.Id()}, []string{f.object.Id()}, nil)
				f.ingest(t, seed)
			} else {
				pair := f.pair(t, f.input, f.owner)
				f.ingest(t, pair...)
				covered := []string{f.object.Id(), pair[0].Id, pair[1].Id}
				if mode == "omitted source parent" {
					covered = []string{f.object.Id(), pair[1].Id}
				}
				seed, manifest := sourceStructuralSeed(t, f, []string{pair[1].Id}, covered, nil)
				switch mode {
				case "foreign signed control":
					foreign := blockAddWriter(t, f.object)
					_, full, err := managedsource.VerifyEnvelope(f.object.tree.Header(), seed)
					require.NoError(t, err)
					f.ingest(t, sourceStructuralSigned(t, f, full.DataType, full.Data, full.PreviousIds, foreign))
				case "epoch without seed":
					f.ingest(t, sourceStructuralEpoch(t, f, pair[0].Id, manifest.SeedSHA256, []string{pair[1].Id}, nil))
				case "group without epoch":
					f.ingest(t, sourceStructuralGroup(t, f, pair[0].Id, pair[1].Id, []string{pair[1].Id}))
				default:
					f.ingest(t, seed)
					if mode == "mismatched seed hash" {
						f.ingest(t, sourceStructuralEpoch(t, f, seed.Id, managedsource.Hash("different seed"), []string{seed.Id}, nil))
					}
					if mode == "competing epochs" {
						first := sourceStructuralEpoch(t, f, seed.Id, manifest.SeedSHA256, []string{seed.Id}, nil)
						second := sourceStructuralEpoch(t, f, seed.Id, manifest.SeedSHA256, []string{seed.Id}, nil)
						f.ingest(t, first)
						f.ingest(t, second)
					}
				}
			}
			heads := append([]string(nil), f.object.tree.Heads()...)
			observation, err := f.object.ObserveManagedSourceEditorMode(ctx)
			require.Error(t, err)
			require.Empty(t, observation.Contract, "partial/foreign controls must not fall back to legacy mode")
			require.False(t, errors.Is(err, managedsource.ErrHistoryCapacity), "invalid control proof is never overflow")
			require.Equal(t, heads, f.object.tree.Heads())
		})
	}
}

func TestManagedSourceStructuralRejectsSourceUpdateAfterControl(t *testing.T) {
	f, pair := sourceStructuralFixture(t)
	ctx := context.Background()
	seed, _ := sourceStructuralSeed(t, f, []string{pair[1].Id}, []string{f.object.Id(), pair[0].Id, pair[1].Id}, nil)
	f.ingest(t, seed)
	revision, err := managedsource.Revision(f.identity, f.object.Id(), []string{seed.Id})
	require.NoError(t, err)
	input := f.input
	input.OperationID, input.Title, input.Paragraph = uuid.NewString(), "stale legacy title", "stale legacy body"
	input.Previous = &managedsource.Reference{LogicalID: f.identity.LogicalID, ObjectID: f.object.Id(),
		ProjectionID: f.identity.ProjectionID, Revision: revision}
	binding, err := managedsource.NewBinding(f.identity, input)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	title := arena.NewObject()
	title.Set("any.name", arena.NewString(input.Title))
	first := f.signed(t, crdt.Change{Dataset: "objects", DataVersion: "v1",
		TraceIds: managedsource.TraceIDs(binding, "title"),
		Records:  []crdt.RecordChange{{Id: f.object.Id(), Ops: []crdt.Op{{Type: crdt.OpSet, Payload: title}}}}},
		[]string{seed.Id}, f.owner)
	second := f.signed(t, crdt.Change{Dataset: "editor_blocks", DataVersion: "v1",
		TraceIds: managedsource.TraceIDs(binding, "update"),
		Records: []crdt.RecordChange{{Id: f.identity.ProjectionID, Ops: []crdt.Op{{Type: crdt.OpSet,
			Path: []string{"text"}, Payload: arena.NewString(input.Paragraph)}}}}},
		[]string{first.Id}, f.owner)
	f.ingest(t, first, second)
	_, err = f.object.CaptureManagedSource(ctx, f.identity)
	require.ErrorIs(t, err, managedsource.ErrConflict)
	_, err = f.read(ctx, nil)
	require.ErrorIs(t, err, managedsource.ErrConflict)
}

func TestManagedSourceStructuralObservationRechecksNativeCompletionAndACL(t *testing.T) {
	for _, mode := range []string{"cancelled", "revoked", "ACL advanced", "truncated", "corrupt"} {
		t.Run(mode, func(t *testing.T) {
			f := newSourceReadFixture(t)
			pair := f.pair(t, f.input, f.owner)
			f.ingest(t, pair...)
			seed, _ := sourceStructuralSeed(t, f, []string{pair[1].Id}, []string{f.object.Id(), pair[0].Id, pair[1].Id}, nil)
			f.ingest(t, seed)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			original := f.object.tree
			storage := &sourceReadStorageOverride{Storage: original.Storage()}
			observed, err := commitguard.Builder(nil)(storage, original.AclList())
			require.NoError(t, err)
			t.Cleanup(func() { require.NoError(t, observed.Close()) })
			f.object.tree = observed
			storage.visited = 0
			switch mode {
			case "cancelled":
				storage.after = cancel
			case "revoked":
				storage.after = func() { blockRemoveWriter(t, f.object, f.owner) }
			case "ACL advanced":
				storage.after = func() { _ = blockAddWriter(t, f.object) }
			case "truncated":
				storage.truncate = true
			case "corrupt":
				storage.corrupt = true
			}
			heads := append([]string(nil), original.Heads()...)
			observation, err := f.object.ObserveManagedSourceEditorMode(ctx)
			require.Error(t, err)
			require.Empty(t, observation.Contract)
			require.Positive(t, storage.visited)
			require.False(t, errors.Is(err, managedsource.ErrHistoryCapacity))
			require.Equal(t, heads, original.Heads())
			switch mode {
			case "cancelled":
				require.ErrorIs(t, err, context.Canceled)
			case "revoked":
				require.ErrorIs(t, err, managedsource.ErrScope)
			case "ACL advanced":
				require.ErrorIs(t, err, commitguard.ErrNativeACLChanged)
			}
		})
	}
}
