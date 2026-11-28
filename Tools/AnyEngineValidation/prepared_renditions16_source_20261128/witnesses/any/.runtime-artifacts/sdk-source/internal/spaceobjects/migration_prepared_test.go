package spaceobjects

import (
	"bytes"
	"context"
	"errors"
	"strings"
	"sync"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/stretchr/testify/require"
)

func migrationFixtureEntry(t *testing.T, f *definitionFixture, source string) (*migrationintent.Store, *migrationintent.Prepared, crdt.Change) {
	t.Helper()
	journal, err := migrationintent.Open(context.Background(), f.store.db, f.target.Tree().Root().Identity.Account(), f.store.spaceId)
	require.NoError(t, err)
	binding := migrationintent.Binding{StoreID: journal.Identity().StoreID, AccountID: journal.Identity().AccountID, SpaceID: f.store.spaceId, PlanID: strings.Repeat("a", 64), PlanSHA256: strings.Repeat("b", 64), IntentID: migrationintent.Digest([]byte(source)), SourceKey: source}
	spec := []byte(`{"type":"paragraph","text":"prepared migration","nav":{"parentId":"","pos":"m"}}`)
	fingerprint, err := journal.Fingerprint(binding, "editorBlock", spec, spec)
	require.NoError(t, err)
	entry := &migrationintent.Prepared{Binding: binding, Fingerprint: fingerprint, Kind: "editorBlock", Stage: "block", Spec: spec, SourceSpec: spec, SpecSHA256: migrationintent.Digest(spec)}
	change := crdt.Change{Dataset: "editor_blocks", DataVersion: "fixture-v1", NativeObjectPolicy: true,
		Records: []crdt.RecordChange{{Id: "", Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: anyenc.MustParseJson(string(spec))}}}}}
	// Exercise the same helper used for EVERY production opened SyncTree.
	deferIfSyncTree(f.target.Tree())
	return journal, entry, change
}

type lostMigrationAckTree struct {
	objecttree.ObjectTree
	fail bool
}

func (t *lostMigrationAckTree) AddRawChanges(ctx context.Context, payload objecttree.RawChangesPayload) (objecttree.AddResult, error) {
	result, err := t.ObjectTree.AddRawChanges(ctx, payload)
	if err == nil && t.fail {
		t.fail = false
		return result, errors.New("injected response loss after native append")
	}
	return result, err
}

func TestPreparedMigrationRealBlockLostAckAndExactRetry(t *testing.T) {
	f := newDefinitionFixture(t)
	ctx := context.Background()
	journal, proposed, change := migrationFixtureEntry(t, f, "source/block/one")
	writes := 0
	f.beforeStorage = func() { writes++ }
	entry, err := f.target.PrepareMigration(ctx, change, proposed, journal)
	require.NoError(t, err)
	require.Zero(t, writes, "preparation must not append native history")
	require.Len(t, entry.RecordIDs, 1)
	has, err := f.target.Tree().Storage().Has(ctx, entry.ChangeID)
	require.NoError(t, err)
	require.False(t, has)
	tracker := f.trackers[f.target.Id()]
	tracker.ObjectTree = &lostMigrationAckTree{ObjectTree: tracker.ObjectTree, fail: true}
	_, _, err = f.target.CommitMigration(ctx, change, entry)
	require.ErrorContains(t, err, "response loss")
	stored, err := f.target.Tree().Storage().Get(ctx, entry.ChangeID)
	require.NoError(t, err)
	require.True(t, bytes.Equal(stored.RawChange, entry.Raw))
	beforeRetry := writes
	// Reload only the durable native reservation; no response ID was retained.
	recovered, err := journal.Load(ctx, entry.Binding.IntentID, "block")
	require.NoError(t, err)
	result, outcome, err := f.target.CommitMigration(ctx, change, recovered)
	require.NoError(t, err)
	require.Equal(t, "committed", outcome)
	require.Equal(t, entry.ChangeID, result.ChangeId)
	require.Equal(t, entry.RecordIDs, result.RecordIds)
	require.Equal(t, beforeRetry, writes, "lost-ACK retry must append nothing")
	row := f.target.Controller().Get(ctx, "editor_blocks", entry.RecordIDs[0])
	require.Equal(t, "prepared migration", row.GetString("text"))
}

func TestPreparedMigrationConcurrentCommitUsesOneNativeChange(t *testing.T) {
	f := newDefinitionFixture(t)
	ctx := context.Background()
	journal, proposed, change := migrationFixtureEntry(t, f, "source/block/concurrent")
	entry, err := f.target.PrepareMigration(ctx, change, proposed, journal)
	require.NoError(t, err)
	writes := 0
	f.beforeStorage = func() { writes++ }
	var group sync.WaitGroup
	errorsCh := make(chan error, 6)
	outcomes := make(chan string, 6)
	for range 6 {
		group.Add(1)
		go func() {
			defer group.Done()
			_, outcome, err := f.target.CommitMigration(ctx, change, entry)
			errorsCh <- err
			outcomes <- outcome
		}()
	}
	group.Wait()
	close(errorsCh)
	close(outcomes)
	for err := range errorsCh {
		require.NoError(t, err)
	}
	for outcome := range outcomes {
		require.Equal(t, "committed", outcome)
	}
	require.Equal(t, 2, writes, "observer fires before/after ONE real native AddAll")
}

func TestPreparedMigrationCommittedBlockMutationAndDeletionHalt(t *testing.T) {
	for _, mode := range []string{"modified", "deleted"} {
		t.Run(mode, func(t *testing.T) {
			f := newDefinitionFixture(t)
			ctx := context.Background()
			journal, proposed, change := migrationFixtureEntry(t, f, "source/block/"+mode)
			entry, err := f.target.PrepareMigration(ctx, change, proposed, journal)
			require.NoError(t, err)
			_, outcome, err := f.target.CommitMigration(ctx, change, entry)
			require.NoError(t, err)
			require.Equal(t, "committed", outcome)
			op := crdt.Op{Type: crdt.OpSet, Path: []string{"text"}, Payload: anyenc.MustParseJson(`"edited after migration"`)}
			if mode == "deleted" {
				op = crdt.Op{Type: crdt.OpDelete}
			}
			_, err = f.target.LocalWriteCurrentWriter(ctx, crdt.Change{Dataset: "editor_blocks", DataVersion: "fixture-v1", NativeObjectPolicy: true, Records: []crdt.RecordChange{{Id: entry.RecordIDs[0], Ops: []crdt.Op{op}}}})
			require.NoError(t, err)
			before := append([]string(nil), f.target.Tree().Heads()...)
			_, outcome, err = f.target.CommitMigration(ctx, change, entry)
			require.NoError(t, err)
			require.Equal(t, "committed_"+mode, outcome)
			require.Equal(t, before, f.target.Tree().Heads(), "retry must not overwrite/resurrect")
		})
	}
}

func TestPreparedMigrationDefinitionAdvanceMakesEnvelopeObsolete(t *testing.T) {
	f := newDefinitionFixture(t)
	ctx := context.Background()
	journal, proposed, change := migrationFixtureEntry(t, f, "source/block/schema")
	entry, err := f.target.PrepareMigration(ctx, change, proposed, journal)
	require.NoError(t, err)
	_, err = f.owner.LocalWrite(ctx, crdt.Change{Dataset: "datasets", DataVersion: "fixture-v1", Records: []crdt.RecordChange{{Id: "canonical", Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{"shared"}, Payload: anyenc.MustParseJson(`false`)}}}}})
	require.NoError(t, err)
	_, outcome, err := f.target.MigrationStatus(ctx, entry)
	require.NoError(t, err)
	require.Equal(t, "obsolete", outcome)
	_, outcome, err = f.target.CommitMigration(ctx, change, entry)
	require.ErrorIs(t, err, migrationintent.ErrObsolete)
	require.Equal(t, "obsolete", outcome)
	has, err := f.target.Tree().Storage().Has(ctx, entry.ChangeID)
	require.NoError(t, err)
	require.False(t, has)
}

func TestPreparedMigrationRefusesAnotherValidSignedOperation(t *testing.T) {
	f := newDefinitionFixture(t)
	ctx := context.Background()
	journal, proposed, change := migrationFixtureEntry(t, f, "source/block/intended")
	first, err := f.target.PrepareMigration(ctx, change, proposed, journal)
	require.NoError(t, err)
	_, otherProposed, otherChange := migrationFixtureEntry(t, f, "source/block/other")
	otherSpec := []byte(`{"type":"paragraph","text":"different signed operation","nav":{"parentId":"","pos":"m"}}`)
	otherProposed.Spec, otherProposed.SourceSpec, otherProposed.SpecSHA256 = otherSpec, otherSpec, migrationintent.Digest(otherSpec)
	otherProposed.Fingerprint, err = journal.Fingerprint(otherProposed.Binding, otherProposed.Kind, otherSpec, otherSpec)
	require.NoError(t, err)
	otherChange.Records[0].Ops[0].Payload = anyenc.MustParseJson(string(otherSpec))
	other, err := f.target.PrepareMigration(ctx, otherChange, otherProposed, journal)
	require.NoError(t, err)
	// Both envelopes are genuinely signed by the current native writer from
	// the same carrier heads. Substitution must fail before either is appended.
	forged := *first
	forged.ChangeID, forged.Raw, forged.RecordIDs = other.ChangeID, other.Raw, other.RecordIDs
	writes := 0
	f.beforeStorage = func() { writes++ }
	_, _, err = f.target.CommitMigration(ctx, change, &forged)
	require.ErrorIs(t, err, commitguard.ErrNativeCommitGuard)
	require.Zero(t, writes)
	for _, entry := range []*migrationintent.Prepared{first, other} {
		has, err := f.target.Tree().Storage().Has(ctx, entry.ChangeID)
		require.NoError(t, err)
		require.False(t, has)
	}
}
