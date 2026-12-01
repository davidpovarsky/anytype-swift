package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"sort"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// This is the prepared native RECORD boundary, not feature registration.
// No existing writer, replay hook, public Space API or HTTP route invokes it.
// Native record presence alone never certifies an active/current structural
// projection. Deterministic prefix verification, editor semantics, projection
// replay/read/write gates and the full native controls are separate required
// integration before any caller can expose the capability.
const StructuralActivationRecordContract = "pinkha-structural-native-activation-record-v1"
const StructuralActivationManifestBytes = 256 << 10

var (
	ErrStructuralActivationRecord = errors.New("object: invalid structural activation record")
	ErrStructuralActivationSeedChanged = errors.New("object: structural activation seed changed")
	ErrStructuralActivationExists = errors.New("object: structural activation already occurs in native history")
	ErrStructuralActivationPending = errors.New("object: structural activation record outcome requires reconciliation")
)

// Binding is checked against the actual owned journal, signing account, Space
// and native object. ExpectedSeedSHA256 is a consent/concurrency comparison,
// never a caller-supplied checkpoint or substitute for native capture.
type StructuralActivationRecordRequest struct {
	Binding migrationintent.StructuralActivationBinding
	ExpectedSeedSHA256 string
	HistoryLimits StructuralHistoryLimits
	SeedLimits crdt.StructuralSeedLimits
}

// StructuralActivationRecordReceipt is an observation, not an authority token.
// State is prepared, obsolete, stored-awaiting-projection, or outcome-pending.
// CurrentWriterCheckedAtAdmission records a completed check, not a retained
// authorization lease. Successful observations repeat it after their last I/O.
// Raw signed bytes and the native key never leave the SDK-owned journal.
type StructuralActivationRecordReceipt struct {
	Contract string
	Binding migrationintent.StructuralActivationBinding
	SeedSHA256 string
	ChangeID string
	RawSHA256 string
	PayloadSHA256 string
	NativeParents []string
	State string
	NativeRecordObserved bool
	CurrentWriterCheckedAtAdmission bool
	ProjectionQualified bool
}

type structuralActivationManifestRow struct {
	ID string `json:"id"`
	CreationCID string `json:"creationCID"`
	PermanentlyDeleted bool `json:"permanentlyDeleted"`
	CanonicalValue []byte `json:"canonicalValue"`
	CanonicalSHA256 string `json:"canonicalSHA256"`
}

// The wire manifest has no local StoreID, AddSeq, ApplySeq or VersionId.
// CanonicalValue retains the complete ordinary native row, including unknown
// ordinary fields and the FULL nested _ver CID map. No composite field is
// collapsed to a fabricated single writer.
type structuralActivationManifest struct {
	Contract string `json:"contract"`
	SeedContract string `json:"seedContract"`
	AccountID string `json:"accountId"`
	Scope structural.Scope `json:"scope"`
	OperationID string `json:"operationId"`
	SeedSHA256 string `json:"seedSHA256"`
	NativeParents []string `json:"nativeParents"`
	CoveredInputIDs []string `json:"coveredInputIds"`
	Rows []structuralActivationManifestRow `json:"rows"`
}

func structuralActivationReceipt(entry *migrationintent.PreparedStructuralActivation,
	state string, stored bool) *StructuralActivationRecordReceipt {
	return &StructuralActivationRecordReceipt{
		Contract: StructuralActivationRecordContract, Binding: entry.Binding,
		SeedSHA256: entry.SeedSHA256, ChangeID: entry.ChangeID,
		RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256,
		NativeParents: append([]string(nil), entry.NativeParents...),
		State: state, NativeRecordObserved: stored,
		CurrentWriterCheckedAtAdmission: true, ProjectionQualified: false,
	}
}

// The caller holds tree.Lock. This check intentionally does not repair a
// materialization gap or turn an unknown activation into a successful replay.
func (o *Object) structuralActivationOwnerLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, binding migrationintent.StructuralActivationBinding) error {
	if ctx == nil || tree == nil || tree != o.tree || journal == nil || o.ctrl == nil ||
		o.signKey == nil || o.ctrl.ObjectId() != tree.Id() ||
		binding.ObjectID != tree.Id() || binding.SpaceID != o.spaceId ||
		binding.AccountID != o.signKey.GetPublic().Account() ||
		tree.Storage() == nil || tree.Storage().Id() != tree.Id() ||
		tree.Header() == nil || tree.Header().Id != tree.Id() {
		return ErrStructuralActivationRecord
	}
	if _, err := o.structuralNativeEncrypted(ctx, tree); err != nil { return err }
	if err := ctx.Err(); err != nil { return err }
	if o.closed { return ErrClosed }
	if o.deleted { return ErrDeleted }
	if err := journal.CheckStructuralActivationBinding(binding); err != nil { return err }
	if o.writeGate != nil {
		if err := o.writeGate(); err != nil { return err }
	}
	return commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic())
}

func (o *Object) structuralActivationFinalReceiptLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, entry *migrationintent.PreparedStructuralActivation,
	state string, stored bool) (*StructuralActivationRecordReceipt, error) {
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, entry.Binding); err != nil {
		return nil, err
	}
	return structuralActivationReceipt(entry, state, stored), nil
}

func structuralActivationStableSeed(m structuralActivationManifest) (string, error) {
	stable := struct {
		Contract string
		Scope structural.Scope
		NativeFrontier, NativeInputIDs []string
		Rows []struct{ ID, CreationCID, SHA256 string; PermanentlyDeleted bool }
	}{
		Contract: m.SeedContract, Scope: m.Scope,
		NativeFrontier: m.NativeParents, NativeInputIDs: m.CoveredInputIDs,
	}
	for _, row := range m.Rows {
		stable.Rows = append(stable.Rows, struct{ ID, CreationCID, SHA256 string; PermanentlyDeleted bool }{
			row.ID, row.CreationCID, row.CanonicalSHA256, row.PermanentlyDeleted,
		})
	}
	raw, err := json.Marshal(stable)
	if err != nil { return "", err }
	return structuralHistoryDigest(raw), nil
}

func structuralActivationManifestFromSeed(seed StructuralNativeLegacySeed,
	binding migrationintent.StructuralActivationBinding) (structuralActivationManifest, error) {
	var empty structuralActivationManifest
	if seed.Contract != StructuralLegacySeedContract ||
		seed.Scope.SpaceID != binding.SpaceID || seed.Scope.ObjectID != binding.ObjectID ||
		seed.Scope.Dataset != "editor_blocks" || seed.ActivationVerified || seed.CurrentWriterChecked ||
		!migrationintent.ValidID(seed.StableSeedSHA256) ||
		len(seed.NativeFrontier) == 0 || len(seed.NativeFrontier) > 32 ||
		len(seed.NativeInputIDs) == 0 || len(seed.NativeInputIDs) > 4352 ||
		len(seed.Rows) > 4096 {
		return empty, ErrStructuralActivationRecord
	}
	// Conservative JSON/base64 upper accounting is done BEFORE copying or
	// marshaling the manifest. Native capture has its own independent bounds.
	charge := 1024
	add := func(n int) bool {
		if n < 0 || n > StructuralActivationManifestBytes-charge { return false }
		charge += n
		return true
	}
	for _, value := range []string{binding.AccountID, binding.SpaceID, binding.ObjectID,
		binding.OperationID, seed.StableSeedSHA256} {
		if len(value) > 1024 || !add(6*len(value)+16) { return empty, ErrStructuralHistoryBound }
	}
	for _, ids := range [][]string{seed.NativeFrontier, seed.NativeInputIDs} {
		if !sort.StringsAreSorted(ids) || !structuralHistoryUnique(ids) {
			return empty, ErrStructuralActivationRecord
		}
		for _, id := range ids {
			if !structuralHistoryID(id) || !add(6*len(id)+16) { return empty, ErrStructuralHistoryBound }
		}
	}
	for _, row := range seed.Rows {
		if len(row.CanonicalValue) == 0 || len(row.CanonicalValue) > StructuralActivationManifestBytes ||
			!structuralHistoryID(row.ID) || !structuralHistoryID(row.CreationCID) ||
			structuralHistoryDigest(row.CanonicalValue) != row.CanonicalSHA256 ||
			!add(256+6*len(row.ID)+6*len(row.CreationCID)+4*((len(row.CanonicalValue)+2)/3)) {
			return empty, ErrStructuralHistoryBound
		}
	}
	m := structuralActivationManifest{
		Contract: StructuralActivationRecordContract, SeedContract: seed.Contract,
		AccountID: binding.AccountID, Scope: seed.Scope, OperationID: binding.OperationID,
		SeedSHA256: seed.StableSeedSHA256,
		NativeParents: append([]string(nil), seed.NativeFrontier...),
		CoveredInputIDs: append([]string(nil), seed.NativeInputIDs...),
	}
	for _, row := range seed.Rows {
		m.Rows = append(m.Rows, structuralActivationManifestRow{
			ID: row.ID, CreationCID: row.CreationCID, PermanentlyDeleted: row.PermanentlyDeleted,
			CanonicalValue: bytes.Clone(row.CanonicalValue), CanonicalSHA256: row.CanonicalSHA256,
		})
	}
	stable, err := structuralActivationStableSeed(m)
	if err != nil || stable != seed.StableSeedSHA256 { return empty, ErrStructuralActivationRecord }
	return m, nil
}

func structuralActivationEncode(m structuralActivationManifest) ([]byte, error) {
	manifest, err := json.Marshal(m)
	if err != nil || len(manifest) == 0 || len(manifest) > StructuralActivationManifestBytes {
		return nil, ErrStructuralHistoryBound
	}
	a := &anyenc.Arena{}
	change := crdt.Change{
		Dataset: migrationintent.StructuralActivationDataset,
		DataVersion: migrationintent.StructuralActivationDataVersion,
		Records: []crdt.RecordChange{{
			Upsert: true,
			Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{"activation"}, Payload: a.NewString(string(manifest))}},
		}},
	}
	// This is the actual native CRDT codec, not a JSON envelope or a malformed
	// payload used to make an old decoder skip the record.
	payload, err := NewCodec().Encode(&change)
	if err != nil { return nil, err }
	if len(payload) == 0 || len(payload) > migrationintent.StructuralActivationPayloadBytes {
		return nil, ErrStructuralHistoryBound
	}
	if _, err := structuralHistoryPayloadCharge(payload, 1<<20); err != nil { return nil, err }
	return payload, nil
}

func structuralActivationDecode(entry *migrationintent.PreparedStructuralActivation) (structuralActivationManifest, error) {
	var empty structuralActivationManifest
	if entry==nil { return empty,ErrStructuralActivationRecord }
	m,err:=structuralActivationParsePayload(entry.Payload)
	if err!=nil { return empty,err }
	if m.AccountID!=entry.Binding.AccountID || m.Scope.SpaceID!=entry.Binding.SpaceID ||
		m.Scope.ObjectID!=entry.Binding.ObjectID || m.OperationID!=entry.Binding.OperationID ||
		m.SeedSHA256!=entry.SeedSHA256 || !sameStructuralHistoryIDs(m.NativeParents,entry.NativeParents) {
		return empty,ErrStructuralActivationRecord
	}
	for _,id:=range m.CoveredInputIDs {
		if id==entry.ChangeID { return empty,ErrStructuralActivationRecord }
	}
	return m,nil
}

// This parser accepts DATA only. Native recovery uses it on the payload already
// verified/decrypted by CaptureStructuralHistory. It creates no private-journal
// identity and does not treat another peer's StoreID as authority.
func structuralActivationParsePayload(payload []byte) (structuralActivationManifest, error) {
	var empty structuralActivationManifest
	if len(payload) == 0 || len(payload) > migrationintent.StructuralActivationPayloadBytes {
		return empty, ErrStructuralActivationRecord
	}
	// Decoded S2 length is checked before Codec. The encoded input and decoded
	// buffer have separate finite caps; this is not an allocator/RSS guarantee.
	if _, err := structuralHistoryPayloadCharge(payload, 1<<20); err != nil { return empty, err }
	change, err := NewCodec().Decode(payload)
	if err != nil || change.Dataset != migrationintent.StructuralActivationDataset ||
		change.DataVersion != migrationintent.StructuralActivationDataVersion ||
		len(change.TraceIds) != 0 || len(change.Records) != 1 {
		return empty, ErrStructuralActivationRecord
	}
	record := change.Records[0]
	if record.Id != "" || !record.Upsert || len(record.Ops) != 1 {
		return empty, ErrStructuralActivationRecord
	}
	op := record.Ops[0]
	if op.Type != crdt.OpSet || len(op.Path) != 1 || op.Path[0] != "activation" ||
		op.Payload == nil || op.Payload.Type() != anyenc.TypeString {
		return empty, ErrStructuralActivationRecord
	}
	raw := op.Payload.GetStringBytes()
	if len(raw) == 0 || len(raw) > StructuralActivationManifestBytes {
		return empty, ErrStructuralHistoryBound
	}
	var m structuralActivationManifest
	if err := json.Unmarshal(raw, &m); err != nil { return empty, ErrStructuralActivationRecord }
	encoded, err := json.Marshal(m)
	if err != nil || !bytes.Equal(encoded, raw) { return empty, ErrStructuralActivationRecord }
	if m.Contract != StructuralActivationRecordContract || m.SeedContract != StructuralLegacySeedContract ||
		!structuralHistoryID(m.AccountID) || !structuralHistoryID(m.Scope.SpaceID) ||
		!structuralHistoryID(m.Scope.ObjectID) || m.Scope.Dataset != "editor_blocks" ||
		!migrationintent.ValidID(m.OperationID) || !migrationintent.ValidID(m.SeedSHA256) ||
		len(m.NativeParents)==0 || len(m.NativeParents)>32 ||
		!sort.StringsAreSorted(m.NativeParents) || !structuralHistoryUnique(m.NativeParents) ||
		len(m.CoveredInputIDs) == 0 || len(m.CoveredInputIDs) > 4352 ||
		len(m.Rows) > 4096 || !sort.StringsAreSorted(m.CoveredInputIDs) ||
		!structuralHistoryUnique(m.CoveredInputIDs) {
		return empty, ErrStructuralActivationRecord
	}
	inputs := make(map[string]bool, len(m.CoveredInputIDs))
	for _, id := range m.CoveredInputIDs {
		if !structuralHistoryID(id) { return empty, ErrStructuralActivationRecord }
		inputs[id] = true
	}
	if !inputs[m.Scope.ObjectID] { return empty, ErrStructuralActivationRecord }
	for _, parent := range m.NativeParents {
		if !structuralHistoryID(parent) || !inputs[parent] { return empty, ErrStructuralActivationRecord }
	}
	previous := ""
	for _, row := range m.Rows {
		if !structuralHistoryID(row.ID) || row.ID <= previous ||
			!inputs[row.CreationCID] || len(row.CanonicalValue) == 0 ||
			len(row.CanonicalValue) > StructuralActivationManifestBytes ||
			structuralHistoryDigest(row.CanonicalValue) != row.CanonicalSHA256 {
			return empty, ErrStructuralActivationRecord
		}
		previous = row.ID
	}
	stable, err := structuralActivationStableSeed(m)
	if err != nil || stable != m.SeedSHA256 { return empty, ErrStructuralActivationRecord }
	reencoded, err := structuralActivationEncode(m)
	if err != nil || !bytes.Equal(reencoded, payload) {
		return empty, ErrStructuralActivationRecord
	}
	return m, nil
}

func (o *Object) structuralActivationVerifyEnvelopeLocked(ctx context.Context,
	entry *migrationintent.PreparedStructuralActivation) error {
	if _, err := structuralActivationDecode(entry); err != nil { return err }
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), o.tree.Header()).Unmarshall(raw, true)
	if err != nil { return err }
	if change.Id != entry.ChangeID || change.Identity == nil ||
		!change.Identity.Equals(o.signKey.GetPublic()) || change.IsSnapshot || change.IsDerived ||
		!o.structuralEnvelopeEncodingMatches(ctx, o.tree, change) || change.SnapshotId != o.tree.Header().Id ||
		change.DataType != migrationintent.StructuralActivationDataset ||
		change.Timestamp != entry.Timestamp ||
		!structuralHistorySameSet(change.PreviousIds, entry.NativeParents) {
		return ErrStructuralActivationRecord
	}
	return o.structuralCheckPreparedPayload(ctx, o.tree, o.signKey.GetPublic(), raw,
		entry.Payload, migrationintent.StructuralActivationDataset, entry.Timestamp)
}

func (o *Object) structuralActivationStoredLocked(ctx context.Context,
	entry *migrationintent.PreparedStructuralActivation) (bool, error) {
	found, err := o.tree.Storage().Has(ctx, entry.ChangeID)
	if err != nil || !found { return false, err }
	stored, err := o.tree.Storage().Get(ctx, entry.ChangeID)
	if err != nil { return false, err }
	if stored.Id != entry.ChangeID || stored.AddSeq == 0 || stored.OrderId == "" ||
		!bytes.Equal(stored.RawChange, entry.Raw) {
		return false, ErrStructuralActivationRecord
	}
	return true, nil
}

func (o *Object) structuralActivationFreshSeedLocked(ctx context.Context,
	request StructuralActivationRecordRequest) (StructuralNativeLegacySeed, error) {
	seed, err := o.captureStructuralLegacyStateLocked(ctx, request.HistoryLimits, request.SeedLimits)
	if err != nil { return StructuralNativeLegacySeed{}, err }
	if seed.StableSeedSHA256 != request.ExpectedSeedSHA256 {
		return StructuralNativeLegacySeed{}, ErrStructuralActivationSeedChanged
	}
	for _, record := range seed.History.Records {
		if record.Node.DataType == migrationintent.StructuralActivationDataset {
			return StructuralNativeLegacySeed{}, ErrStructuralActivationExists
		}
		if record.Node.Editor != nil && record.Node.Editor.DataVersion != "editor_blocks-v1" {
			return StructuralNativeLegacySeed{}, ErrStructuralActivationRecord
		}
	}
	if err:=o.structuralVerifyCapturedLegacySeedLocked(ctx,seed,request.SeedLimits);err!=nil {
		return StructuralNativeLegacySeed{},err
	}
	return seed, nil
}

func (o *Object) PrepareStructuralActivationRecord(ctx context.Context, journal *migrationintent.Store,
	request StructuralActivationRecordRequest) (*StructuralActivationRecordReceipt, error) {
	if ctx == nil || o.tree == nil || !migrationintent.ValidID(request.ExpectedSeedSHA256) ||
		!request.HistoryLimits.valid() || !request.SeedLimits.Valid() {
		return nil, ErrStructuralActivationRecord
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil { return nil, err }
	entry, err := journal.LoadStructuralActivation(ctx, request.Binding)
	if err == nil {
		if entry.SeedSHA256 != request.ExpectedSeedSHA256 { return nil, migrationintent.ErrStructuralActivationCollision }
		if err = o.structuralActivationVerifyEnvelopeLocked(ctx, entry); err != nil { return nil, err }
		if err = journal.EnsureDurable(ctx); err != nil { return nil, err }
		if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil { return nil, err }
		found, err := o.structuralActivationStoredLocked(ctx, entry)
		if err != nil { return nil, err }
		if found { return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "stored-awaiting-projection", true) }
		if o.applyGap || o.replaying || !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
			return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "obsolete", false)
		}
		if _, _, err = o.structuralPreparedContext(ctx, tree, o.signKey.GetPublic(),
			&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}, request.HistoryLimits); err != nil {
			return nil, err
		}
		return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "prepared", false)
	}
	if !errors.Is(err, migrationintent.ErrNotFound) { return nil, err }
	seed, err := o.structuralActivationFreshSeedLocked(ctx, request)
	if err != nil { return nil, err }
	manifest, err := structuralActivationManifestFromSeed(seed, request.Binding)
	if err != nil { return nil, err }
	payload, err := structuralActivationEncode(manifest)
	if err != nil { return nil, err }
	timestamp := ts(0)
	encrypted, err := o.structuralNativeEncrypted(ctx, tree)
	if err != nil { return nil, err }
	raw, err := tree.PrepareChange(objecttree.SignableChangeContent{
		Data: payload, Key: o.signKey, ShouldBeEncrypted: encrypted,
		DataType: migrationintent.StructuralActivationDataset, Timestamp: timestamp,
	})
	if err != nil { return nil, err }
	if raw == nil || raw.Id == "" || len(raw.RawChange) == 0 ||
		len(raw.RawChange) > migrationintent.StructuralActivationRawBytes {
		return nil, ErrStructuralHistoryBound
	}
	if err = o.structuralManagedControlFutureFits(ctx, tree, raw, request.HistoryLimits); err != nil { return nil, err }
	entry = &migrationintent.PreparedStructuralActivation{
		Contract: migrationintent.StructuralActivationJournalContract, Binding: request.Binding,
		SeedSHA256: seed.StableSeedSHA256, NativeParents: append([]string(nil), seed.NativeFrontier...),
		ChangeID: raw.Id, Raw: bytes.Clone(raw.RawChange), Payload: bytes.Clone(payload),
		RawSHA256: migrationintent.Digest(raw.RawChange), PayloadSHA256: migrationintent.Digest(payload),
		Timestamp: timestamp,
	}
	entry.Fingerprint, err = journal.StructuralActivationFingerprint(
		entry.Binding, entry.SeedSHA256, entry.NativeParents, entry.Payload)
	if err != nil { return nil, err }
	if err = o.structuralActivationVerifyEnvelopeLocked(ctx, entry); err != nil { return nil, err }
	entry, err = journal.ReserveStructuralActivation(ctx, entry)
	if err != nil { return nil, err }
	// A racing unique reservation can return only its FIRST envelope. Verify
	// that exact returned envelope and the current fence, never the proposal.
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil { return nil, err }
	if err = o.structuralActivationVerifyEnvelopeLocked(ctx, entry); err != nil { return nil, err }
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) { return nil, ErrStructuralActivationSeedChanged }
	if _, _, err = o.structuralPreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}, request.HistoryLimits); err != nil { return nil, err }
	return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "prepared", false)
}

func (o *Object) CommitStructuralActivationRecord(ctx context.Context, journal *migrationintent.Store,
	request StructuralActivationRecordRequest) (*StructuralActivationRecordReceipt, error) {
	if ctx == nil || o.tree == nil || !migrationintent.ValidID(request.ExpectedSeedSHA256) ||
		!request.HistoryLimits.valid() || !request.SeedLimits.Valid() {
		return nil, ErrStructuralActivationRecord
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil { return nil, err }
	entry, err := journal.LoadStructuralActivation(ctx, request.Binding)
	if err != nil { return nil, err }
	if entry.SeedSHA256 != request.ExpectedSeedSHA256 { return nil, migrationintent.ErrStructuralActivationCollision }
	if err = o.structuralActivationVerifyEnvelopeLocked(ctx, entry); err != nil { return nil, err }
	found, err := o.structuralActivationStoredLocked(ctx, entry)
	if err != nil { return nil, err }
	if found { return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "stored-awaiting-projection", true) }
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		observed, observeErr := o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "obsolete", false)
		if observeErr != nil { return nil, observeErr }
		return observed, migrationintent.ErrObsolete
	}
	seed, err := o.structuralActivationFreshSeedLocked(ctx, request)
	if err != nil { return nil, err }
	manifest, err := structuralActivationManifestFromSeed(seed, request.Binding)
	if err != nil { return nil, err }
	payload, err := structuralActivationEncode(manifest)
	if err != nil { return nil, err }
	if !bytes.Equal(payload, entry.Payload) { return nil, ErrStructuralActivationSeedChanged }
	// Re-establish durability even if only the previous logical journal
	// commit survived a lost ACK. No native append precedes this barrier.
	if err = journal.EnsureDurable(ctx); err != nil { return nil, err }
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil { return nil, err }
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: bytes.Clone(entry.Raw)}
	appendCtx, _, err := o.structuralPreparedContext(ctx, tree, o.signKey.GetPublic(), raw, request.HistoryLimits)
	if err != nil { return nil, err }
	_, err = tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
	})
	if err != nil {
		o.setApplyGap(true)
		return structuralActivationReceipt(entry, "outcome-pending", false),
			errors.Join(ErrStructuralActivationPending, err)
	}
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	found, err = o.structuralActivationStoredLocked(ctx, entry)
	if err != nil || !found {
		o.setApplyGap(true)
		return structuralActivationReceipt(entry, "outcome-pending", false),
			errors.Join(ErrStructuralActivationPending, err)
	}
	// The ordinary replay may not know this new record yet. Do not run it
	// here or certify its watermark/projection by the append alone.
	return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "stored-awaiting-projection", true)
}

func (o *Object) StructuralActivationRecordStatus(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.StructuralActivationBinding) (*StructuralActivationRecordReceipt, error) {
	if ctx == nil || o.tree == nil { return nil, ErrStructuralActivationRecord }
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, binding); err != nil { return nil, err }
	entry, err := journal.LoadStructuralActivation(ctx, binding)
	if err != nil { return nil, err }
	if err = o.structuralActivationVerifyEnvelopeLocked(ctx, entry); err != nil { return nil, err }
	found, err := o.structuralActivationStoredLocked(ctx, entry)
	if err != nil { return nil, err }
	if found { return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "stored-awaiting-projection", true) }
	if o.applyGap || o.replaying || !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "obsolete", false)
	}
	if _, _, err = o.structuralPreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}, DefaultStructuralHistoryLimits()); err != nil {
		return nil, err
	}
	// Status does not assert durability, recapture the seed, or append.
	// Commit still performs all three before entering the native guard.
	return o.structuralActivationFinalReceiptLocked(ctx, tree, journal, entry, "prepared", false)
}
