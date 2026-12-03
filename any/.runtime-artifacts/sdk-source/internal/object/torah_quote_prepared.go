package object

import (
	"context"
	"encoding/json"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// Closed private admission selects the payload and complete proof window.
// Complete-window editing keeps original v2 payload bytes. Every mode retains
// the original owner/current ACL/frontier/first-envelope journal/append guards.
type structuralEditorGroupGrammar uint8

const (
	originalEditorGroup structuralEditorGroupGrammar = iota
	torahQuoteEditorGroup
	completeWindowEditorGroup
	completeRichEditorGroup
	structuralManagedAssetAppend
	structuralManagedAssetReference
	completeTableEditorGroup
	structuralRelationValueGroup
)

func (g structuralEditorGroupGrammar) valid() bool {
	return g == originalEditorGroup || g == torahQuoteEditorGroup || g == completeWindowEditorGroup || g == completeRichEditorGroup || g == structuralManagedAssetAppend || g == structuralManagedAssetReference || g == completeTableEditorGroup || g == structuralRelationValueGroup
}
func (g structuralEditorGroupGrammar) dataVersion() string {
	if g == structuralRelationValueGroup { return migrationintent.StructuralRelationValueGrammar }
	if g == structuralManagedAssetAppend { return managedAssetVersion }
	if g == torahQuoteEditorGroup {
		return structural.TorahQuoteDataVersion
	}
	return structural.EditorLifecycleDataVersion
}
func (g structuralEditorGroupGrammar) dataType() string {
	if g == structuralRelationValueGroup { return "objects" }
	if g == structuralManagedAssetAppend { return "managed_document_assets" }
	if g == torahQuoteEditorGroup {
		return structural.TorahQuoteNativeDataType
	}
	return structural.EditorLifecycleNativeDataType
}
func (g structuralEditorGroupGrammar) journalContract() string {
	if g == structuralRelationValueGroup { return migrationintent.StructuralRelationValueJournalContract }
	if g == structuralManagedAssetAppend { return migrationintent.StructuralManagedAssetAppendJournalContract }
	if g == structuralManagedAssetReference { return migrationintent.StructuralManagedAssetReferenceJournalContract }
	if g == completeTableEditorGroup { return migrationintent.StructuralEditorTableJournalContract }
	if g == completeRichEditorGroup { return migrationintent.StructuralEditorRichJournalContract }
	if g == completeWindowEditorGroup {
		return migrationintent.StructuralEditorCompleteJournalContract
	}
	if g == torahQuoteEditorGroup {
		return migrationintent.TorahQuoteJournalContract
	}
	return migrationintent.StructuralEditorGroupJournalContract
}
func (g structuralEditorGroupGrammar) fingerprint(journal *migrationintent.Store,
	entry *migrationintent.PreparedStructuralEditorGroup) (string, error) {
	if !g.valid() {
		return "", ErrStructuralEditorGroupRecord
	}
	if g == structuralManagedAssetAppend || g == structuralManagedAssetReference {
		return journal.StructuralManagedAssetFingerprint(g == structuralManagedAssetReference, entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if g == structuralRelationValueGroup {
		return journal.StructuralRelationValueFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if g == completeTableEditorGroup {
		return journal.StructuralEditorTableFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if g == completeRichEditorGroup {
		return journal.StructuralEditorRichFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if g == completeWindowEditorGroup {
		return journal.StructuralEditorCompleteFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID,
			entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload)
	}
	if g == torahQuoteEditorGroup {
		return journal.TorahQuoteFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID,
			entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload)
	}
	return journal.StructuralEditorGroupFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID,
		entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload)
}
func (g structuralEditorGroupGrammar) load(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.StructuralEditorGroupBinding) (*migrationintent.PreparedStructuralEditorGroup, error) {
	if !g.valid() {
		return nil, ErrStructuralEditorGroupRecord
	}
	if g == structuralManagedAssetAppend || g == structuralManagedAssetReference { return journal.LoadStructuralManagedAsset(ctx, g == structuralManagedAssetReference, binding) }
	if g == completeTableEditorGroup { return journal.LoadStructuralEditorTable(ctx, binding) }
	if g == structuralRelationValueGroup { return journal.LoadStructuralRelationValue(ctx, binding) }
	if g == completeRichEditorGroup { return journal.LoadStructuralEditorRich(ctx, binding) }
	if g == completeWindowEditorGroup {
		return journal.LoadStructuralEditorComplete(ctx, binding)
	}
	if g == torahQuoteEditorGroup {
		return journal.LoadTorahQuote(ctx, binding)
	}
	return journal.LoadStructuralEditorGroup(ctx, binding)
}
func (g structuralEditorGroupGrammar) reserve(ctx context.Context, journal *migrationintent.Store,
	entry *migrationintent.PreparedStructuralEditorGroup) (*migrationintent.PreparedStructuralEditorGroup, error) {
	if !g.valid() {
		return nil, ErrStructuralEditorGroupRecord
	}
	if g == structuralManagedAssetAppend || g == structuralManagedAssetReference { return journal.ReserveStructuralManagedAsset(ctx, g == structuralManagedAssetReference, entry) }
	if g == completeTableEditorGroup { return journal.ReserveStructuralEditorTable(ctx, entry) }
	if g == structuralRelationValueGroup { return journal.ReserveStructuralRelationValue(ctx, entry) }
	if g == completeRichEditorGroup { return journal.ReserveStructuralEditorRich(ctx, entry) }
	if g == completeWindowEditorGroup {
		return journal.ReserveStructuralEditorComplete(ctx, entry)
	}
	if g == torahQuoteEditorGroup {
		return journal.ReserveTorahQuote(ctx, entry)
	}
	return journal.ReserveStructuralEditorGroup(ctx, entry)
}

func (o *Object) torahQuoteManagedOwnerLocked(ctx context.Context, tree objecttree.ObjectTree) error {
	encrypted, err := o.structuralNativeEncrypted(ctx, tree)
	if err != nil {
		return err
	}
	if encrypted {
		return ErrManagedStructuralUnavailable
	}
	return nil
}
func (o *Object) structuralEditorRequestOwnerLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, request StructuralEditorGroupRequest) error {
	if !request.grammar.valid() {
		return ErrStructuralEditorGroupRecord
	}
	if request.grammar == torahQuoteEditorGroup || request.grammar == completeWindowEditorGroup || request.grammar == completeRichEditorGroup || request.grammar == structuralManagedAssetAppend || request.grammar == structuralManagedAssetReference || request.grammar == completeTableEditorGroup || request.grammar == structuralRelationValueGroup {
		if err := o.torahQuoteManagedOwnerLocked(ctx, tree); err != nil {
			return err
		}
	}
	return o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding)
}

// OwnTorahQuoteGroupRequest creates immutable intent, not native authority. It
// runs before journal/cache I/O; every native operation repeats full validation.
// The public legacy request keeps its zero-value strict v2 format.
func OwnTorahQuoteGroupRequest(binding migrationintent.StructuralEditorGroupBinding,
	input structural.TorahQuoteGroup, historyLimits StructuralHistoryLimits,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (StructuralEditorGroupRequest, error) {
	empty := StructuralEditorGroupRequest{}
	if input.OperationID != binding.OperationID {
		return empty, ErrTorahQuoteNative
	}
	request := StructuralEditorGroupRequest{Binding: binding, EpochCID: input.Group.Epoch,
		SeedActivationCID: input.Baseline.SeedActivationCID, ExpectedSeedSHA256: input.Baseline.SeedSHA256,
		ExpectedProjectionSHA256: input.Baseline.ProjectionSHA256,
		ExpectedNativeParents:    input.Baseline.NativeParents, Group: input.Group,
		HistoryLimits: historyLimits, SeedLimits: seedLimits, Limits: limits,
		grammar: torahQuoteEditorGroup, quote: &input}
	if _, _, err := structuralEditorGroupOwnIntent(request); err != nil {
		return empty, err
	}
	body, err := json.Marshal(input)
	if err != nil || len(body) > limits.GroupBytes {
		return empty, structural.ErrLimit
	}
	var owned structural.TorahQuoteGroup
	if json.Unmarshal(body, &owned) != nil {
		return empty, ErrTorahQuoteNative
	}
	request.quote = &owned
	request.Group = owned.Group
	request.ExpectedNativeParents = append([]string(nil), owned.Baseline.NativeParents...)
	return request, nil
}

func structuralEditorGroupEncodeIntent(request StructuralEditorGroupRequest) ([]crdt.RecordChange, error) {
	scope := structural.Scope{SpaceID: request.Binding.SpaceID, ObjectID: request.Binding.ObjectID, Dataset: "editor_blocks"}
	if !request.grammar.valid() {
		return nil, ErrStructuralEditorGroupRecord
	}
	if request.grammar == torahQuoteEditorGroup {
		q := request.quote
		if q == nil || q.OperationID != request.Binding.OperationID || q.Group.Epoch != request.EpochCID ||
			q.Baseline.SeedActivationCID != request.SeedActivationCID || q.Baseline.SeedSHA256 != request.ExpectedSeedSHA256 ||
			q.Baseline.ProjectionSHA256 != request.ExpectedProjectionSHA256 ||
			!structuralHistorySameSet(q.Baseline.NativeParents, request.ExpectedNativeParents) {
			return nil, ErrTorahQuoteNative
		}
		if _, _, _, err := torahQuoteBirthContent(*q, request.SeedLimits, request.Limits); err != nil {
			return nil, err
		}
		return structural.EncodeTorahQuoteRecords(scope, *q, request.Limits)
	}
	if request.grammar == completeRichEditorGroup {
		if _, err := structuralRichIntentOperation(request.richIntent); err != nil { return nil, err }
	} else if request.grammar == completeTableEditorGroup {
		if _, err := structuralTableIntentOperation(request.richIntent); err != nil { return nil, err }
	} else if request.grammar == structuralManagedAssetReference {
		if _, err := structuralAssetReferenceIntent(request.richIntent); err != nil { return nil, err }
	} else if len(request.richIntent) != 0 { return nil, ErrStructuralEditorGroupRecord }
	if request.quote != nil {
		return nil, ErrStructuralEditorGroupRecord
	}
	return structural.EncodeEditorLifecycleRecords(scope, request.Group, request.Limits)
}

func (native *structuralEditorPreparedNative) receipt(entry *migrationintent.PreparedStructuralEditorGroup,
	state string, stored, writerChecked, preflightChecked bool) *StructuralEditorGroupReceipt {
	out := structuralEditorGroupReceipt(entry, native.recordIDs, state, stored, writerChecked, preflightChecked)
	if native.assetRecord != nil { out.assetRecord = native.assetRecord }
	if native.quoteEvidence != nil {
		// Preserve only immutable small native proof; not source bytes or the
		// complete editor in the original protected acknowledgement journal.
		proof := *native.quoteEvidence
		proof.Input = structural.TorahQuoteGroup{}
		out.quoteEvidence = &proof
	}
	return out
}

// These are native-produced comparison hashes, not a new signature or ACK.
// A public DTO constructed by a caller cannot acquire the private joined proof.
func (receipt *StructuralEditorGroupReceipt) TorahQuoteRecordEvidence() (inputSHA, sourceSHA, finalBlockID string, ok bool) {
	if receipt == nil || receipt.Contract != structural.TorahQuoteDataVersion || receipt.Grammar != structural.TorahQuoteDataVersion ||
		receipt.quoteEvidence == nil || len(receipt.NativeRecordIDs) != 2 ||
		receipt.quoteEvidence.FinalBlockID != receipt.NativeRecordIDs[1] {
		return "", "", "", false
	}
	return receipt.quoteEvidence.InputSHA256, receipt.quoteEvidence.SourceSHA256, receipt.quoteEvidence.FinalBlockID, true
}
