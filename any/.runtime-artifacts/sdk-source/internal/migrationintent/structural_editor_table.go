package migrationintent

import (
	"context"
	"encoding/json"
)

// Same collection/key/transaction/first envelope as every original editor
// admission. Only the closed admission plus its immutable table intent differs.
const StructuralEditorTableJournalContract = "pinkha-complete-table-source-journal-v1"

func structuralEditorTableFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralEditorTableJournalContract, StructuralEditorGroupGrammar}
}

func (s *Store) StructuralEditorTableFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload, intent []byte) (string, error) {
	if !structuralEditorRichIntentValid(intent) {
		return "", ErrStructuralEditorGroupJournal
	}
	base, err := s.structuralEditorGroupFingerprint(structuralEditorTableFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
	if err != nil {
		return "", err
	}
	raw, err := json.Marshal(struct{ Contract, GroupFingerprint, IntentSHA256 string }{
		StructuralEditorTableJournalContract, base, Digest(intent)})
	if err != nil {
		return "", err
	}
	return Digest(raw), nil
}

func (s *Store) LoadStructuralEditorTable(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, structuralEditorTableFormat(), binding)
}

func (s *Store) ReserveStructuralEditorTable(ctx context.Context,
	entry *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, structuralEditorTableFormat(), entry)
}
