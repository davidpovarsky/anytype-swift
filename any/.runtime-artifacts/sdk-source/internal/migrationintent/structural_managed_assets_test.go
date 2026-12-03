package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralManagedAssetSharedJournalCollisionAndColdRecovery(t *testing.T) {
	ctx := context.Background()
	f := newEditorGroupJournalFixture(t)
	old := editorGroupJournalEntry(t, f.store, "asset-old-preserved")
	oldBytes, err := json.Marshal(old)
	require.NoError(t, err)
	_, err = f.store.ReserveStructuralEditorGroup(ctx, old)
	require.NoError(t, err)
	var firsts []*PreparedStructuralEditorGroup
	for _, reference := range []bool{false, true} {
		label := "append"
		if reference {
			label = "reference"
		}
		e := editorGroupJournalEntry(t, f.store, "asset-"+label)
		format := structuralManagedAssetFormat(reference)
		e.Contract, e.Grammar = format.contract, format.grammar
		e.Intent = []byte(`{"immutable":"` + label + `"}`)
		e.Fingerprint, err = f.store.StructuralManagedAssetFingerprint(reference, e.Binding, e.EpochCID, e.SeedActivationCID, e.SeedSHA256, e.ExpectedProjectionSHA256, e.NativeParents, e.Payload, e.Intent)
		require.NoError(t, err)
		first, err := f.store.ReserveStructuralManagedAsset(ctx, reference, e)
		require.NoError(t, err)
		firsts = append(firsts, first)
		for _, read := range []func(context.Context, StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error){f.store.LoadStructuralEditorGroup, f.store.LoadStructuralEditorComplete, f.store.LoadTorahQuote, f.store.LoadStructuralEditorRich} {
			_, err = read(ctx, e.Binding)
			require.Error(t, err)
		}
		_, err = f.store.LoadStructuralManagedAsset(ctx, !reference, e.Binding)
		require.Error(t, err)
		changed := copyEditorGroupJournalEntry(t, e)
		changed.Intent = []byte(`{"immutable":"changed"}`)
		changed.Fingerprint, err = f.store.StructuralManagedAssetFingerprint(reference, changed.Binding, changed.EpochCID, changed.SeedActivationCID, changed.SeedSHA256, changed.ExpectedProjectionSHA256, changed.NativeParents, changed.Payload, changed.Intent)
		require.NoError(t, err)
		_, err = f.store.ReserveStructuralManagedAsset(ctx, reference, changed)
		require.ErrorIs(t, err, ErrStructuralEditorGroupCollision)
	}
	// Each raw/payload is within its own cap but base64 + all row metadata must
	// still fit the unchanged whole serialized row bound.
	huge := copyEditorGroupJournalEntry(t, firsts[0])
	huge.Binding.OperationID = Digest([]byte("asset-whole-row-bound"))
	huge.Raw = bytes.Repeat([]byte("r"), StructuralEditorGroupRawBytes)
	huge.Payload = bytes.Repeat([]byte("p"), StructuralEditorGroupPayloadBytes)
	huge.RawSHA256 = Digest(huge.Raw)
	huge.PayloadSHA256 = Digest(huge.Payload)
	huge.Intent = append(append([]byte(`{"x":"`), bytes.Repeat([]byte("x"), StructuralEditorRichIntentBytes-8)...), []byte(`"}`)...)
	huge.Fingerprint, err = f.store.StructuralManagedAssetFingerprint(false, huge.Binding, huge.EpochCID, huge.SeedActivationCID, huge.SeedSHA256, huge.ExpectedProjectionSHA256, huge.NativeParents, huge.Payload, huge.Intent)
	require.NoError(t, err)
	// The original encoding may fit; admission always uses full encoded size.
	encoded, err := json.Marshal(huge)
	require.NoError(t, err)
	if len(encoded) > StructuralEditorGroupEntryBytes {
		_, err = f.store.ReserveStructuralManagedAsset(ctx, false, huge)
		require.Error(t, err)
	}
	require.NoError(t, f.db.Close())
	f.db = nil
	f.open(t)
	for i, e := range firsts {
		got, err := f.store.LoadStructuralManagedAsset(ctx, i == 1, e.Binding)
		require.NoError(t, err)
		require.Equal(t, e, got)
		same, err := f.store.ReserveStructuralManagedAsset(ctx, i == 1, e)
		require.NoError(t, err)
		require.Equal(t, e, same)
	}
	retained, err := f.store.LoadStructuralEditorGroup(ctx, old.Binding)
	require.NoError(t, err)
	after, err := json.Marshal(retained)
	require.NoError(t, err)
	require.Equal(t, oldBytes, after)
}
