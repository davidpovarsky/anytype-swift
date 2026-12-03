package migrationintent

import (
	"context"
	"encoding/json"
)

const StructuralManagedAssetAppendJournalContract = "pinkha-structural-managed-asset-append-journal-v1"
const StructuralManagedAssetReferenceJournalContract = "pinkha-structural-managed-asset-reference-journal-v1"

func structuralManagedAssetAppendFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralManagedAssetAppendJournalContract, "managed-asset-v2"}
}
func structuralManagedAssetReferenceFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralManagedAssetReferenceJournalContract, StructuralEditorGroupGrammar}
}
func structuralManagedAssetFormat(reference bool) structuralGroupJournalFormat {
	if reference {
		return structuralManagedAssetReferenceFormat()
	}
	return structuralManagedAssetAppendFormat()
}

// Same shared operation key, original canonical row/transaction/byte ceiling.
// The full first envelope and immutable intent are owned by the existing row.
func (s *Store) structuralManagedAssetFingerprint(f structuralGroupJournalFormat, b StructuralEditorGroupBinding,
	epoch, seed, seedHash, projection string, parents []string, payload, intent []byte) (string, error) {
	if (f != structuralManagedAssetAppendFormat() && f != structuralManagedAssetReferenceFormat()) || !structuralEditorRichIntentValid(intent) {
		return "", ErrStructuralEditorGroupJournal
	}
	base, err := s.structuralEditorGroupFingerprint(f, b, epoch, seed, seedHash, projection, parents, payload)
	if err != nil {
		return "", err
	}
	raw, err := json.Marshal(struct{ Contract, GroupFingerprint, IntentSHA256 string }{f.contract, base, Digest(intent)})
	if err != nil {
		return "", err
	}
	return Digest(raw), nil
}
func (s *Store) StructuralManagedAssetFingerprint(reference bool, b StructuralEditorGroupBinding,
	epoch, seed, seedHash, projection string, parents []string, payload, intent []byte) (string, error) {
	return s.structuralManagedAssetFingerprint(structuralManagedAssetFormat(reference), b, epoch, seed, seedHash, projection, parents, payload, intent)
}
func (s *Store) LoadStructuralManagedAsset(ctx context.Context, reference bool, b StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, structuralManagedAssetFormat(reference), b)
}
func (s *Store) ReserveStructuralManagedAsset(ctx context.Context, reference bool, e *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, structuralManagedAssetFormat(reference), e)
}
