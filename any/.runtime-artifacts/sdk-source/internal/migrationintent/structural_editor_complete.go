package migrationintent

import "context"

// The same original operation key, collection and first-envelope transaction
// bind this distinct admission. Grammar and all signed payload bytes stay v2.
// The pair is included in the original immutable fingerprint, so changing
// routes cannot reopen, rebase or replace a previously reserved operation.
const StructuralEditorCompleteJournalContract = "pinkha-structural-editor-complete-window-journal-v1"

func structuralEditorCompleteFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralEditorCompleteJournalContract, StructuralEditorGroupGrammar}
}

func (s *Store) StructuralEditorCompleteFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload []byte) (string, error) {
	return s.structuralEditorGroupFingerprint(structuralEditorCompleteFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
}

func (s *Store) LoadStructuralEditorComplete(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, structuralEditorCompleteFormat(), binding)
}

func (s *Store) ReserveStructuralEditorComplete(ctx context.Context,
	entry *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, structuralEditorCompleteFormat(), entry)
}
