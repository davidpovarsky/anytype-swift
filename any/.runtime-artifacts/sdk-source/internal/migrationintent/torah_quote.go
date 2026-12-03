package migrationintent

import "context"

// Closed admission pairs use the SAME original operation key, collection,
// transaction, first-envelope reservation and durability barrier. Original v2,
// quote, and complete-window methods never adopt another admission's first
// reservation. This supplies no signature, ACL, projection or append authority.
const TorahQuoteJournalContract = "pinkha-torah-quote-journal-v1"
const TorahQuoteGrammar = "pinkha-torah-quote-insertion-v1"

type structuralGroupJournalFormat struct{ contract, grammar string }

func originalStructuralGroupFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralEditorGroupJournalContract, StructuralEditorGroupGrammar}
}
func torahQuoteGroupFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{TorahQuoteJournalContract, TorahQuoteGrammar}
}

func (f structuralGroupJournalFormat) valid() bool {
	return f == originalStructuralGroupFormat() || f == torahQuoteGroupFormat() || f == structuralEditorCompleteFormat() || f == structuralEditorRichFormat() || f == structuralManagedAssetAppendFormat() || f == structuralManagedAssetReferenceFormat() || f == structuralEditorTableFormat() || f == structuralRelationValueFormat()
}

// Keep original package-level helpers available to its existing controls.
func (s *Store) validateStructuralEditorGroup(entry *PreparedStructuralEditorGroup) error {
	return s.validateStructuralEditorGroupForFormat(originalStructuralGroupFormat(), entry)
}
func (s *Store) readStructuralEditorGroup(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.readStructuralEditorGroupForFormat(ctx, originalStructuralGroupFormat(), binding)
}

// Existing exported signatures, wire bytes and defaults remain unchanged.
func (s *Store) StructuralEditorGroupFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload []byte) (string, error) {
	return s.structuralEditorGroupFingerprint(originalStructuralGroupFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
}
func (s *Store) LoadStructuralEditorGroup(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, originalStructuralGroupFormat(), binding)
}
func (s *Store) ReserveStructuralEditorGroup(ctx context.Context,
	proposed *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, originalStructuralGroupFormat(), proposed)
}

func (s *Store) TorahQuoteFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload []byte) (string, error) {
	return s.structuralEditorGroupFingerprint(torahQuoteGroupFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
}
func (s *Store) LoadTorahQuote(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, torahQuoteGroupFormat(), binding)
}
func (s *Store) ReserveTorahQuote(ctx context.Context,
	proposed *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, torahQuoteGroupFormat(), proposed)
}
