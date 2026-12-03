package migrationintent

import (
	"context"
	"encoding/json"
)

// Same collection/key/transaction/first envelope as every original editor
// admission. Only the closed admission plus its immutable relation intent differs.
const StructuralRelationValueJournalContract = "pinkha-structural-relation-value-journal-v1"
const StructuralRelationValueGrammar = "pinkha-structural-relation-value-v1"

func structuralRelationValueFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralRelationValueJournalContract, StructuralRelationValueGrammar}
}

func (s *Store) StructuralRelationValueFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload, intent []byte) (string, error) {
	if !structuralEditorRichIntentValid(intent) {
		return "", ErrStructuralEditorGroupJournal
	}
	base, err := s.structuralEditorGroupFingerprint(structuralRelationValueFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
	if err != nil {
		return "", err
	}
	raw, err := json.Marshal(struct{ Contract, GroupFingerprint, IntentSHA256 string }{
		StructuralRelationValueJournalContract, base, Digest(intent)})
	if err != nil {
		return "", err
	}
	return Digest(raw), nil
}

func (s *Store) LoadStructuralRelationValue(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, structuralRelationValueFormat(), binding)
}

func (s *Store) ReserveStructuralRelationValue(ctx context.Context,
	entry *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, structuralRelationValueFormat(), entry)
}
