package migrationintent

import (
	"context"
	"encoding/json"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralRelationSharedJournalIsolation(t *testing.T) {
	ctx := context.Background()
	f := newEditorGroupJournalFixture(t)
	old := editorGroupJournalEntry(t, f.store, "relation-old-mode-history")
	oldBody, err := json.Marshal(old)
	require.NoError(t, err)
	require.NotContains(t, string(oldBody), "intent")
	_, err = f.store.ReserveStructuralEditorGroup(ctx, old)
	require.NoError(t, err)
	entry := editorGroupJournalEntry(t, f.store, "relation-new-intent")
	entry.Contract = StructuralRelationValueJournalContract
	entry.Grammar = StructuralRelationValueGrammar
	entry.Intent = []byte(`{"Comparison":{"DefinitionSHA256":"original"},"Operation":{"Kind":"set-relation-values","OwnerID":"owner","PropertyID":"property","Values":["any://target"]}}`)
	refresh := func(e *PreparedStructuralEditorGroup) {
		e.Fingerprint, err = f.store.StructuralRelationValueFingerprint(e.Binding, e.EpochCID, e.SeedActivationCID, e.SeedSHA256, e.ExpectedProjectionSHA256, e.NativeParents, e.Payload, e.Intent)
		require.NoError(t, err)
	}
	refresh(entry)
	first, err := f.store.ReserveStructuralRelationValue(ctx, entry)
	require.NoError(t, err)
	_, err = f.store.LoadStructuralEditorGroup(ctx, entry.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	_, err = f.store.LoadStructuralEditorComplete(ctx, entry.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	_, err = f.store.LoadTorahQuote(ctx, entry.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	_, err = f.store.LoadStructuralEditorRich(ctx, entry.Binding)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	oldAsRich := copyEditorGroupJournalEntry(t, old)
	oldAsRich.Contract = StructuralRelationValueJournalContract
	oldAsRich.Grammar = StructuralRelationValueGrammar
	oldAsRich.Intent = append([]byte(nil), entry.Intent...)
	refresh(oldAsRich)
	_, err = f.store.ReserveStructuralRelationValue(ctx, oldAsRich)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	changed := copyEditorGroupJournalEntry(t, entry)
	changed.Intent = []byte(`{"Comparison":{"DefinitionSHA256":"changed"},"Operation":{"Kind":"set-relation-values","OwnerID":"owner","PropertyID":"property","Values":["any://target"]}}`)
	refresh(changed)
	_, err = f.store.ReserveStructuralRelationValue(ctx, changed)
	require.ErrorIs(t, err, ErrStructuralEditorGroupCollision)
	oldWithIntent := copyEditorGroupJournalEntry(t, old)
	oldWithIntent.Intent = entry.Intent
	_, err = f.store.ReserveStructuralEditorGroup(ctx, oldWithIntent)
	require.ErrorIs(t, err, ErrStructuralEditorGroupJournal)
	require.NoError(t, f.db.Close())
	f.db = nil
	f.open(t)
	recovered, err := f.store.LoadStructuralRelationValue(ctx, entry.Binding)
	require.NoError(t, err)
	require.Equal(t, first, recovered)
	replayed, err := f.store.ReserveStructuralRelationValue(ctx, entry)
	require.NoError(t, err)
	require.Equal(t, first, replayed)
	retainedOld, err := f.store.LoadStructuralEditorGroup(ctx, old.Binding)
	require.NoError(t, err)
	retainedBody, err := json.Marshal(retainedOld)
	require.NoError(t, err)
	require.Equal(t, oldBody, retainedBody)
}
