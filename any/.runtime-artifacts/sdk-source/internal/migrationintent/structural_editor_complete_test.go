package migrationintent

import (
	"context"
	"testing"

	"github.com/stretchr/testify/require"
)

// Real original private-journal persistence only. These opaque fixture bytes
// make no native signature, ACL, projection or append-authority claim.
func TestStructuralEditorCompleteJournalAdmissionSurvivesReopen(t *testing.T) {
	ctx := context.Background()
	f := newEditorGroupJournalFixture(t)
	old := editorGroupJournalEntry(t, f.store, "original-route-first")
	oldStored, err := f.store.ReserveStructuralEditorGroup(ctx, old)
	require.NoError(t, err)
	_, err = f.store.LoadStructuralEditorComplete(ctx, old.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)

	complete := editorGroupJournalEntry(t, f.store, "complete-route-first")
	complete.Contract = StructuralEditorCompleteJournalContract
	complete.Fingerprint, err = f.store.StructuralEditorCompleteFingerprint(complete.Binding, complete.EpochCID,
		complete.SeedActivationCID, complete.SeedSHA256, complete.ExpectedProjectionSHA256, complete.NativeParents, complete.Payload)
	require.NoError(t, err)
	first, err := f.store.ReserveStructuralEditorComplete(ctx, complete)
	require.NoError(t, err)
	require.Equal(t, StructuralEditorGroupGrammar, first.Grammar, "inner signed v2 bytes do not become quote grammar")
	_, err = f.store.LoadStructuralEditorGroup(ctx, complete.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	_, err = f.store.LoadTorahQuote(ctx, complete.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)

	// Same original operation key: changing just the admission pair cannot
	// replace either route's first reservation, even with a recomputed digest.
	oldAsComplete := copyEditorGroupJournalEntry(t, old)
	oldAsComplete.Contract = StructuralEditorCompleteJournalContract
	oldAsComplete.Fingerprint, err = f.store.StructuralEditorCompleteFingerprint(oldAsComplete.Binding,
		oldAsComplete.EpochCID, oldAsComplete.SeedActivationCID, oldAsComplete.SeedSHA256,
		oldAsComplete.ExpectedProjectionSHA256, oldAsComplete.NativeParents, oldAsComplete.Payload)
	require.NoError(t, err)
	_, err = f.store.ReserveStructuralEditorComplete(ctx, oldAsComplete)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	completeAsOld := copyEditorGroupJournalEntry(t, complete)
	completeAsOld.Contract = StructuralEditorGroupJournalContract
	refreshEditorGroupJournalEntry(t, f.store, completeAsOld)
	_, err = f.store.ReserveStructuralEditorGroup(ctx, completeAsOld)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)

	require.NoError(t, f.db.Close())
	f.db = nil
	f.open(t)
	retained, err := f.store.LoadStructuralEditorComplete(ctx, complete.Binding)
	require.NoError(t, err)
	require.Equal(t, first, retained)
	retainedOld, err := f.store.LoadStructuralEditorGroup(ctx, old.Binding)
	require.NoError(t, err)
	require.Equal(t, oldStored, retainedOld)
	_, err = f.store.LoadStructuralEditorGroup(ctx, complete.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	_, err = f.store.LoadStructuralEditorComplete(ctx, old.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	changed := copyEditorGroupJournalEntry(t, retained)
	changed.Payload = []byte("different bounded immutable input")
	changed.PayloadSHA256 = Digest(changed.Payload)
	changed.Fingerprint, err = f.store.StructuralEditorCompleteFingerprint(changed.Binding, changed.EpochCID,
		changed.SeedActivationCID, changed.SeedSHA256, changed.ExpectedProjectionSHA256, changed.NativeParents, changed.Payload)
	require.NoError(t, err)
	_, err = f.store.ReserveStructuralEditorComplete(ctx, changed)
	require.ErrorIs(t, err, ErrStructuralEditorGroupCollision)
	retained, err = f.store.LoadStructuralEditorComplete(ctx, complete.Binding)
	require.NoError(t, err)
	require.Equal(t, first, retained)
}
