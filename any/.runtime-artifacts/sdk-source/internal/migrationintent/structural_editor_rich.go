package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
)

// Same collection/key/transaction/first envelope as every original editor
// admission. Only the closed admission plus its immutable rich intent differs.
const StructuralEditorRichJournalContract = "pinkha-structural-editor-complete-rich-journal-v1"
const StructuralEditorRichIntentBytes = 262144

func structuralEditorRichFormat() structuralGroupJournalFormat {
	return structuralGroupJournalFormat{StructuralEditorRichJournalContract, StructuralEditorGroupGrammar}
}

func structuralEditorRichIntentValid(intent []byte) bool {
	if len(intent) == 0 || len(intent) > StructuralEditorRichIntentBytes {
		return false
	}
	var value any
	d := json.NewDecoder(bytes.NewReader(intent))
	d.UseNumber()
	if d.Decode(&value) != nil {
		return false
	}
	raw, err := json.Marshal(value)
	return err == nil && bytes.Equal(raw, intent)
}

func (s *Store) StructuralEditorRichFingerprint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string,
	nativeParents []string, payload, intent []byte) (string, error) {
	if !structuralEditorRichIntentValid(intent) {
		return "", ErrStructuralEditorGroupJournal
	}
	base, err := s.structuralEditorGroupFingerprint(structuralEditorRichFormat(), binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256, nativeParents, payload)
	if err != nil {
		return "", err
	}
	raw, err := json.Marshal(struct{ Contract, GroupFingerprint, IntentSHA256 string }{
		StructuralEditorRichJournalContract, base, Digest(intent)})
	if err != nil {
		return "", err
	}
	return Digest(raw), nil
}

func (s *Store) LoadStructuralEditorRich(ctx context.Context,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	return s.loadStructuralEditorGroup(ctx, structuralEditorRichFormat(), binding)
}

func (s *Store) ReserveStructuralEditorRich(ctx context.Context,
	entry *PreparedStructuralEditorGroup) (*PreparedStructuralEditorGroup, error) {
	return s.reserveStructuralEditorGroup(ctx, structuralEditorRichFormat(), entry)
}
