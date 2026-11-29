package object

import (
	"bytes"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// Actual disposable native tree/ACL/encryption/journal/projection DB fixtures.
// The registered editor is the inherited explicit DefaultHandler clone; this
// tests the private native epoch/replay/read boundary, not an ANY/Space/HTTP
// capability or the separately unimplemented prepared-group operation API.
// No key, plaintext private record or complete prepared envelope is logged.
func editorEpochNativeFixture(t *testing.T, label string) (
	*activationNativeFixture, StructuralEditorEpochRequest) {
	t.Helper()
	f := newActivationNativeFixture(t, true)
	seedRequest := f.request(t, label+"-seed")
	_ = activationNativePrepared(t, f, seedRequest)
	seed, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, seedRequest)
	require.NoError(t, err)
	require.True(t, seed.NativeRecordObserved)
	require.False(t, seed.ProjectionQualified)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	binding := seedRequest.Binding
	binding.OperationID = migrationintent.Digest([]byte(label + "-explicit-v2-epoch"))
	return f, StructuralEditorEpochRequest{
		Binding: binding, SeedActivationCID: seed.ChangeID,
		ExpectedSeedSHA256: seed.SeedSHA256,
		HistoryLimits:      DefaultStructuralHistoryLimits(),
		SeedLimits:         crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits(),
	}
}

func editorEpochNativePrepared(t *testing.T, f *activationNativeFixture,
	request StructuralEditorEpochRequest) *StructuralEditorEpochReceipt {
	t.Helper()
	before := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	result, err := f.obj.PrepareStructuralEditorEpoch(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.NotNil(t, result)
	require.Equal(t, "prepared", result.State)
	require.Equal(t, StructuralEditorEpochContract, result.Contract)
	require.Equal(t, structural.EditorLifecycleDataVersion, result.Grammar)
	require.Equal(t, request.Binding, result.Binding)
	require.Equal(t, request.SeedActivationCID, result.SeedActivationCID)
	require.Equal(t, request.ExpectedSeedSHA256, result.SeedSHA256)
	require.True(t, result.CurrentWriterCheckedAtAdmission)
	require.False(t, result.NativeRecordObserved)
	require.False(t, result.ProjectionQualified)
	require.Equal(t, before, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
	stored, err := f.obj.Tree().Storage().Has(f.ctx, result.ChangeID)
	require.NoError(t, err)
	require.False(t, stored)
	return result
}

func editorEpochNativeCommit(t *testing.T, f *activationNativeFixture,
	request StructuralEditorEpochRequest) *StructuralEditorEpochReceipt {
	t.Helper()
	prepared := editorEpochNativePrepared(t, f, request)
	before := f.storage.appends
	stored, err := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.Equal(t, prepared.RawSHA256, stored.RawSHA256)
	require.Equal(t, "stored-awaiting-projection", stored.State)
	require.True(t, stored.NativeRecordObserved)
	require.True(t, stored.CurrentWriterCheckedAtAdmission)
	require.False(t, stored.ProjectionQualified)
	require.Equal(t, before+1, f.storage.appends)
	return stored
}

func editorEpochNativeRows(t *testing.T, f *activationNativeFixture) []crdt.StructuralLegacyRow {
	t.Helper()
	tree := f.obj.Tree()
	tree.Lock()
	defer tree.Unlock()
	rows, err := f.obj.Controller().ReadStructuralLegacyRows(f.ctx, crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	require.True(t, rows.CollectionPresent)
	return rows.Rows
}

func editorEpochNativeRead(t *testing.T, f *activationNativeFixture, epoch string) *StructuralEditorProjectionRead {
	t.Helper()
	view, err := f.obj.ReadStructuralEditorProjection(f.ctx, epoch,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	require.NotNil(t, view)
	require.Equal(t, StructuralEditorProjectionReadContract, view.Contract)
	require.Equal(t, structural.EditorLifecycleDataVersion, view.Grammar)
	require.Equal(t, epoch, view.EpochCID)
	require.True(t, view.CurrentSignedFrontierVerified)
	require.True(t, view.WholeGroupSemanticsVerified)
	require.True(t, view.AtomicallyPublished)
	require.True(t, view.Provisional)
	require.False(t, view.CurrentWriterLeaseGranted)
	return view
}

func TestStructuralEditorEpochSignedReservationAndCurrentProjection(t *testing.T) {
	f, request := editorEpochNativeFixture(t, "epoch-positive")
	ordinaryBefore := editorEpochNativeRows(t, f)
	first := editorEpochNativePrepared(t, f, request)
	entry, err := f.journal.LoadStructuralActivation(f.ctx, request.Binding)
	require.NoError(t, err)
	again := editorEpochNativePrepared(t, f, request)
	require.Equal(t, first, again, "the first exact signed envelope is retained")
	retained, err := f.journal.LoadStructuralActivation(f.ctx, request.Binding)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(entry, retained),
		"every immutable reservation field, including exact first envelope, must match")
	require.Equal(t, entry.ChangeID, retained.ChangeID)
	require.Equal(t, entry.Fingerprint, retained.Fingerprint)
	require.Equal(t, entry.RawSHA256, retained.RawSHA256)
	require.True(t, bytes.Equal(entry.Raw, retained.Raw))
	require.True(t, bytes.Equal(entry.Payload, retained.Payload))
	before := f.storage.appends
	stored, err := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, first.ChangeID, stored.ChangeID)
	require.True(t, stored.NativeRecordObserved)
	require.False(t, stored.ProjectionQualified)
	require.Equal(t, before+1, f.storage.appends)
	raw, err := f.obj.Tree().Storage().Get(f.ctx, first.ChangeID)
	require.NoError(t, err)
	require.True(t, bytes.Equal(entry.Raw, raw.RawChange))
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	view := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Equal(t, request.SeedActivationCID, view.SeedActivationCID)
	require.Equal(t, request.ExpectedSeedSHA256, view.SeedSHA256)
	require.Len(t, view.Blocks, 1)
	require.Equal(t, f.seedRecordID, view.Blocks[0].ID)
	require.Equal(t, f.seedRecordID, view.Blocks[0].OriginID)
	require.Equal(t, "שלום 🌱", view.Blocks[0].RawText)
	require.Equal(t, "שלום 🌱", view.Blocks[0].DisplayText)
	value, err := (&anyenc.Parser{}).Parse(view.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.True(t, value.GetBool("unknownFixtureField", "retain"))
	require.Equal(t, ordinaryBefore, editorEpochNativeRows(t, f),
		"derived publication must not rewrite the ordinary source row or its metadata")
	tree := f.obj.Tree()
	tree.Lock()
	oldProjection, oldErr := f.obj.Controller().ReadStructuralProjection(f.ctx)
	tree.Unlock()
	require.NoError(t, oldErr)
	require.Nil(t, oldProjection, "the existing v1 read API reports no v1 projection")
	position, digest := view.Position, view.ProjectionSHA256
	view.Blocks[0].CanonicalContent[0] ^= 1
	view.NativeFrontier[0] = "caller-mutated"
	second := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Equal(t, digest, second.ProjectionSHA256)
	require.Equal(t, position, second.Position, "a current read does not advance ordinary replay")
	require.Equal(t, first.NativeParents, stored.NativeParents)
	require.Equal(t, before+1, f.storage.appends)
	status, err := f.obj.StructuralEditorEpochStatus(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.True(t, status.NativeRecordObserved)
	require.False(t, status.ProjectionQualified, "record reconciliation never mints a projection certificate")
}

func TestStructuralEditorEpochLostAppendReplyRetainsFirstEnvelope(t *testing.T) {
	f, request := editorEpochNativeFixture(t, "epoch-lost-ack")
	prepared := editorEpochNativePrepared(t, f, request)
	lost := errors.New("fixture: reply lost after the actual epoch append")
	f.obj.tree = &activationNativeLostAckTree{ObjectTree: f.obj.tree, fail: lost}
	before := f.storage.appends
	pending, err := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
	require.ErrorIs(t, err, lost)
	require.ErrorIs(t, err, ErrStructuralActivationPending)
	require.NotNil(t, pending)
	require.Equal(t, prepared.ChangeID, pending.ChangeID)
	require.Equal(t, "outcome-pending", pending.State)
	require.False(t, pending.NativeRecordObserved)
	require.False(t, pending.ProjectionQualified)
	require.Equal(t, before+1, f.storage.appends)
	require.True(t, f.obj.applyGap)
	status, err := f.obj.StructuralEditorEpochStatus(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.True(t, status.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, status.ChangeID)
	require.Equal(t, prepared.RawSHA256, status.RawSHA256)
	reconciled, err := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, status, reconciled)
	require.False(t, reconciled.ProjectionQualified)
	_ = editorEpochNativeRead(t, f, prepared.ChangeID)
	require.False(t, f.obj.applyGap, "the actual native read fence catches up the pending projection")
	require.Equal(t, before+1, f.storage.appends)
}

func TestStructuralEditorEpochColdReaderUsesHistoricalAuthority(t *testing.T) {
	f, request := editorEpochNativeFixture(t, "epoch-read-only-cold")
	stored := editorEpochNativeCommit(t, f, request)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	activationNativeACLRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
		return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
			Identities: []crypto.PubKey{f.writer.GetPublic()},
			Change:     list.ReadKeyChangePayload{MetadataKey: metadata, ReadKey: crypto.NewAES()},
		})
	})
	before := f.storage.appends
	cold, err := activationReplayCold(t, f, true)
	require.NoError(t, err)
	require.NotNil(t, cold.obj)
	require.Nil(t, cold.obj.signKey)
	require.Zero(t, cold.writeChecks)
	require.False(t, cold.obj.buildingTree)
	view, err := cold.obj.ReadStructuralEditorProjection(f.ctx, stored.ChangeID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.True(t, view.CurrentSignedFrontierVerified)
	require.True(t, view.WholeGroupSemanticsVerified)
	require.True(t, view.AtomicallyPublished)
	require.True(t, view.Provisional)
	require.False(t, view.CurrentWriterLeaseGranted)
	require.Equal(t, request.SeedActivationCID, view.SeedActivationCID)
	require.Equal(t, request.ExpectedSeedSHA256, view.SeedSHA256)
	require.Len(t, view.Blocks, 1)
	require.Equal(t, f.seedRecordID, view.Blocks[0].ID)
	require.Equal(t, "שלום 🌱", view.Blocks[0].DisplayText)
	require.NoError(t, cold.obj.ColdRestore(f.ctx))
	require.Zero(t, cold.writeChecks, "historical replay must not consult this reader's current writer gate")
	require.Equal(t, before, f.storage.appends)
}

func TestStructuralEditorEpochRefusesChangedPrefixHeadAndOldJournalGrammar(t *testing.T) {
	for _, mode := range []string{"changed-before-prepare", "changed-after-prepare", "old-operation-id", "root-is-not-seed"} {
		t.Run(mode, func(t *testing.T) {
			f, request := editorEpochNativeFixture(t, mode)
			var prepared *StructuralEditorEpochReceipt
			if mode == "changed-after-prepare" {
				prepared = editorEpochNativePrepared(t, f, request)
			}
			if mode == "changed-before-prepare" || mode == "changed-after-prepare" {
				f.edit(t, "ordinary editor change after the exact seed")
			}
			if mode == "old-operation-id" {
				request.Binding.OperationID = migrationintent.Digest([]byte(mode + "-seed"))
			}
			if mode == "root-is-not-seed" {
				request.SeedActivationCID = f.obj.Id()
			}
			before := f.storage.appends
			heads := append([]string(nil), f.obj.Tree().Heads()...)
			if prepared != nil {
				result, err := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
				require.ErrorIs(t, err, migrationintent.ErrObsolete)
				require.NotNil(t, result)
				require.Equal(t, "obsolete", result.State)
				require.Equal(t, prepared.ChangeID, result.ChangeID)
				require.False(t, result.NativeRecordObserved)
				require.False(t, result.ProjectionQualified)
			} else {
				result, err := f.obj.PrepareStructuralEditorEpoch(f.ctx, f.journal, request)
				require.Nil(t, result)
				switch mode {
				case "changed-before-prepare":
					require.ErrorIs(t, err, ErrStructuralEditorEpochInterveningEdit)
				case "old-operation-id":
					require.ErrorIs(t, err, ErrStructuralEditorEpoch,
						"the old seed envelope cannot be relabeled as the explicit v2 epoch")
				case "root-is-not-seed":
					require.ErrorIs(t, err, ErrStructuralActivationPrefix)
				}
			}
			require.Equal(t, before, f.storage.appends)
			require.Equal(t, heads, f.obj.Tree().Heads())
			if prepared != nil {
				stored, err := f.obj.Tree().Storage().Has(f.ctx, prepared.ChangeID)
				require.NoError(t, err)
				require.False(t, stored)
			}
		})
	}
}

func TestStructuralEditorEpochAndGroupsRefuseGenericMutationRoutes(t *testing.T) {
	for _, mode := range []string{"epoch-control", "versioned-group"} {
		t.Run(mode, func(t *testing.T) {
			f, _ := editorEpochNativeFixture(t, "generic-"+mode)
			ordinary := editorEpochNativeRows(t, f)
			position, appends := f.obj.Controller().StructuralProjectionPosition(), f.storage.appends
			change := crdt.Change{Dataset: StructuralEditorEpochDataset, DataVersion: StructuralEditorEpochContract,
				VersionId: crdt.VersionId("untrusted-caller-negative-only")}
			if mode == "versioned-group" {
				change.Dataset = "editor_blocks"
				change.DataVersion = structural.EditorLifecycleDataVersion
			}
			// Caller data cannot select the protected implementation, even on
			// an empty record vector or a caller-stamped local VersionId.
			_, err := f.obj.LocalWrite(f.ctx, change)
			require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
			_, err = f.obj.LocalSet(f.ctx, change)
			require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
			_, err = f.obj.InjectedSet(f.ctx, change)
			require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
			err = f.obj.ApplyDecoded(f.ctx, change)
			require.ErrorIs(t, err, ErrStructuralEditorPreparedRoute)
			require.Equal(t, position, f.obj.Controller().StructuralProjectionPosition())
			require.Equal(t, appends, f.storage.appends)
			require.Equal(t, ordinary, editorEpochNativeRows(t, f))
		})
	}
}

func TestStructuralEditorEpochReplayRefusesFalseSignedClaimsAndCompetingEpoch(t *testing.T) {
	for _, mode := range []string{"author", "seed-checkpoint", "foreign-data-type", "competing-epoch"} {
		t.Run(mode, func(t *testing.T) {
			f, request := editorEpochNativeFixture(t, "false-"+mode)
			prepared := editorEpochNativePrepared(t, f, request)
			entry, err := f.journal.LoadStructuralActivation(f.ctx, request.Binding)
			require.NoError(t, err)
			manifest, err := structuralEditorEpochParse(entry.Payload)
			require.NoError(t, err, "the constructor starts with the real admitted closed payload")
			dataType := StructuralEditorEpochDataset
			switch mode {
			case "author":
				_, foreign, keyErr := crypto.GenerateRandomEd25519KeyPair()
				require.NoError(t, keyErr)
				manifest.AccountID = foreign.Account()
			case "seed-checkpoint":
				manifest.SeedCheckpointSHA256 = migrationintent.Digest([]byte("different complete seed checkpoint"))
			case "foreign-data-type":
				dataType = "unrelated-native-control"
			case "competing-epoch":
				stored, commitErr := f.obj.CommitStructuralEditorEpoch(f.ctx, f.journal, request)
				require.NoError(t, commitErr)
				require.Equal(t, prepared.ChangeID, stored.ChangeID)
				require.NoError(t, f.obj.ColdRestore(f.ctx))
				manifest.OperationID = migrationintent.Digest([]byte("another explicitly signed epoch"))
				manifest.NativeParents = append([]string(nil), f.obj.Tree().Heads()...)
			}
			payload, err := structuralEditorEpochEncode(manifest)
			require.NoError(t, err)
			_, err = structuralEditorEpochParse(payload)
			require.NoError(t, err, "the negative must reach signed native replay, not fail its byte grammar")
			before := f.obj.Controller().StructuralProjectionPosition()
			raw := activationReplayAppend(t, f, payload, dataType)
			err = f.obj.ColdRestore(f.ctx)
			require.ErrorIs(t, err, ErrStructuralEditorReplay)
			switch mode {
			case "author", "seed-checkpoint":
				require.ErrorIs(t, err, ErrStructuralEditorEpoch)
			case "competing-epoch":
				require.ErrorIs(t, err, ErrStructuralEditorEpochAmbiguous)
			}
			require.Equal(t, before, f.obj.Controller().StructuralProjectionPosition())
			require.True(t, f.obj.applyGap)
			stored, readErr := f.obj.Tree().Storage().Get(f.ctx, raw.Id)
			require.NoError(t, readErr)
			require.True(t, bytes.Equal(raw.RawChange, stored.RawChange),
				"invalid projection claims remain retained encrypted native history")
		})
	}
}
