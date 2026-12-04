package sourceimpl

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/golang/snappy"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/source"
	"github.com/anyproto/anytype-heart/pb"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// ManagedTableReadback has no public constructor or writable fields. It binds
// one original verified history to its actual source/tree/root/heads/ACL. It is
// never a capture, current writer permission, or authority for another Apply.
type ManagedTableReadback struct {
	owner *treeSource
	tree objecttree.ObjectTree
	rootID, rootSHA256, aclHeadID string
	heads []string
	requestSHA256 [sha256.Size]byte
	evidence *ManagedTableIntentEvidence
	effect *state.ManagedTableRowHeaderEffect
}

// Original owner lock held by the caller; no lookup or replacement is made.
func RequireManagedTableOriginalSourceTree(original source.Source, tree objecttree.ObjectTree) error {
	owner, ok := original.(*treeSource)
	if !ok || owner == nil || tree == nil || owner.ObjectTree != tree { return objecttree.ErrVerifiedHistoryUnavailable }
	return nil
}

// These methods belong only to the existing private treeSource. They avoid a
// sourceimpl -> clientspace -> owner -> sourceimpl import cycle, without a
// registry, loader, callback or constructible authority. Callers first require
// this exact private native type and keep the original source/tree identity.
func (owner *treeSource) ManagedTableWriterTreeCurrent(tree objecttree.ObjectTree) error {
	return RequireManagedTableOriginalSourceTree(owner, tree)
}

func (owner *treeSource) ManagedTableWriterCompatibility(ctx context.Context, retained []byte) (interface { RequireCurrent(source.Source, []byte) error }, error) {
	return ReadManagedTableHistoryCompatibility(ctx, owner, retained)
}

func (owner *treeSource) ManagedTableWriterReadback(ctx context.Context, retained []byte) (interface {
	RequireCurrent(source.Source, []byte) error
	Result(source.Source, []byte, *state.State) (*contract.WriterResult, error)
}, error) {
	return ReadManagedTableReadback(ctx, owner, retained)
}

// ReadManagedTableReadback must run outside the original owner/tree/ACL locks.
// ONE full original ReadVerifiedStoredHistory feeds both the raw compatibility
// veto and existing signed-intent lookup. Ambiguous compatibility errors are
// errors, never a permissive "unsupported" or "not found" interpretation.
func ReadManagedTableReadback(ctx context.Context, original source.Source, retained []byte) (*ManagedTableReadback, error) {
	owner, ok := original.(*treeSource)
	if !ok || owner == nil || owner.ObjectTree == nil || ctx == nil { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	wanted, capture, err := contract.IntentForRetainedRequest(retained)
	if err != nil { return nil, err }
	if owner.Id() != capture.ObjectID || owner.SpaceID() != capture.SpaceID || owner.ObjectTree.Id() != capture.RootID { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	tree := owner.ObjectTree
	history, err := objecttree.ReadVerifiedStoredHistory(ctx, tree)
	if err != nil { return nil, err }
	if owner.ObjectTree != tree || history == nil || history.RootID != capture.RootID || history.ACLHeadID == "" || len(history.HeadIDs) == 0 { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	if err = objecttree.ValidateVerifiedHistoryEnvelopes(history); err != nil { return nil, err }
	decoded, parents := map[string]*pb.Change{}, map[string][]string{}
	matchedNativeMetadata := map[string]bool{}
	decodedTotal, rootCount := 0, 0
	for _, record := range history.Records {
		if err = ctx.Err(); err != nil { return nil, err }
		if record.Raw == nil || record.Change == nil || record.Raw.Id != record.Change.Id { return nil, objecttree.ErrVerifiedHistoryUnavailable }
		if record.Raw.Id == history.RootID {
			rootCount++
			digest := sha256.Sum256(record.Raw.RawChange)
			if hex.EncodeToString(digest[:]) != capture.RootSHA256 { return nil, objecttree.ErrVerifiedHistoryUnavailable }
			root, rootErr := objecttree.UnmarshallRoot(record.Raw)
			if rootErr != nil { return nil, rootErr }
			if err = contract.ValidateOriginalRootPayload(root.ChangePayload); err != nil { return nil, err }
			continue
		}
		raw := record.Plaintext
		if record.Change.DataType == dataTypeSnappy {
			length, decodeErr := snappy.DecodedLen(raw)
			if decodeErr != nil || length > changeSizeLimit || decodedTotal > objecttree.VerifiedHistoryMaximumBytes-length { return nil, objecttree.ErrVerifiedHistoryBounds }
			raw, err = snappy.Decode(nil, raw)
			if err != nil { return nil, err }
		} else if record.Change.DataType != "" { return nil, contract.ErrCompatibility }
		if len(raw) > changeSizeLimit || decodedTotal > objecttree.VerifiedHistoryMaximumBytes-len(raw) { return nil, objecttree.ErrVerifiedHistoryBounds }
		decodedTotal += len(raw)
		// This original descriptor veto distinguishes neither benign unknowns
		// from ambiguous duplicates nor normalized scalars: every error refuses.
		if err = contract.ValidateOriginalChangeWire(raw); err != nil { return nil, err }
		value, decodeErr := UnmarshalChangeStrict(record.Change, record.Plaintext)
		if decodeErr != nil { return nil, decodeErr }
		change, valid := value.(*pb.Change)
		if !valid || change == nil || decoded[record.Raw.Id] != nil { return nil, objecttree.ErrVerifiedHistoryUnavailable }
		if err = contract.RequireOriginalChangeCompatibility(raw, change); err != nil { return nil, err }
		if err = requireOriginalMetadataCompatibility(change); err != nil { return nil, err }
		decoded[record.Raw.Id] = change
		parents[record.Raw.Id] = append([]string(nil), record.Change.PreviousIds...)
		// Original PushChange writes params.Time.Unix() to both fields and
		// this tranche's guard excludes snapshots. A different, valid signed
		// metadata spelling remains evidence only, never this closed effect.
		matchedNativeMetadata[record.Raw.Id] = change.Timestamp == record.Change.Timestamp && !record.Change.IsSnapshot && !record.Change.IsDerived
	}
	if rootCount != 1 { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	evidence, err := findManagedTableIntentEvidence(history, wanted, capture.RootSHA256)
	if err != nil && !errors.Is(err, ErrManagedTableIntentNotObserved) { return nil, err }
	if owner.ObjectTree != tree { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	proof := &ManagedTableReadback{owner: owner, tree: tree, rootID: capture.RootID,
		rootSHA256: capture.RootSHA256, aclHeadID: history.ACLHeadID, heads: append([]string(nil), history.HeadIDs...),
		requestSHA256: sha256.Sum256(retained), evidence: evidence}
	if evidence != nil {
		change := decoded[evidence.NativeChangeID]
		// Original BuildState carries the maximum business version through
		// history. A record that also changes this metadata is not this closed
		// row-only effect. This is not a minimum-reader/version declaration.
		if version, valid := managedTableAncestorVersion(history.RootID, evidence.NativeParentIDs, decoded, parents); valid && change != nil && change.Version == version && matchedNativeMetadata[evidence.NativeChangeID] {
			// A known but unrelated effect keeps only signed-record evidence.
			// Invalid/unknown raw wire has already refused the whole read above.
			proof.effect, _ = state.VerifyManagedTableRecordEffect(capture, change)
		}
	}
	return proof, nil
}

func managedTableAncestorVersion(root string, heads []string, changes map[string]*pb.Change, parents map[string][]string) (uint32, bool) {
	stack, seen := append([]string(nil), heads...), map[string]bool{}
	var version uint32
	for len(stack) > 0 {
		id := stack[len(stack)-1]; stack = stack[:len(stack)-1]
		if seen[id] { continue }
		seen[id] = true
		if id == root { continue }
		change := changes[id]
		if change == nil || len(parents[id]) == 0 || len(seen) > len(changes)+1 { return 0, false }
		if change.Version > version { version = change.Version }
		stack = append(stack, parents[id]...)
	}
	return version, true
}

// RequireCurrent is called under the original loaded owner/tree lock, with no
// ACL lock held. It captures nothing new and does not use pre-write old heads.
func (proof *ManagedTableReadback) RequireCurrent(original source.Source, retained []byte) error {
	owner, ok := original.(*treeSource)
	if proof == nil || !ok || owner == nil || owner != proof.owner || owner.ObjectTree != proof.tree ||
		owner.Id() != proof.rootID || proof.requestSHA256 != sha256.Sum256(retained) { return objecttree.ErrVerifiedHistoryUnavailable }
	header := proof.tree.Header()
	if header == nil || header.Id != proof.rootID || !sameManagedTableParents(proof.heads, proof.tree.Heads()) { return objecttree.ErrVerifiedHistoryUnavailable }
	digest := sha256.Sum256(header.RawChange)
	if hex.EncodeToString(digest[:]) != proof.rootSHA256 { return objecttree.ErrVerifiedHistoryUnavailable }
	acl := proof.tree.AclList()
	if acl == nil { return objecttree.ErrVerifiedHistoryUnavailable }
	acl.RLock()
	defer acl.RUnlock()
	if acl.Head() == nil || acl.Head().Id != proof.aclHeadID { return objecttree.ErrVerifiedHistoryUnavailable }
	return nil
}

// Result returns detached evidence after RequireCurrent plus the original
// session/owner/current-writer fences. It does not set nativeOwnerAuthorized.
func (proof *ManagedTableReadback) Result(original source.Source, retained []byte, current *state.State) (*contract.WriterResult, error) {
	if err := proof.RequireCurrent(original, retained); err != nil { return nil, err }
	result, err := contract.NewWriterResult("outcome-pending", retained)
	if err != nil || proof.evidence == nil { return result, err }
	e := proof.evidence
	result.State = "signed-record-observed"
	result.SignedRecord = &contract.WriterSignedRecord{NativeChangeID: e.NativeChangeID,
		NativeRawChange: bytes.Clone(e.NativeRawChange), NativeRawSHA256: e.NativeRawSHA256,
		NativeParentIDs: append([]string(nil), e.NativeParentIDs...), ObservedHeadIDs: append([]string(nil), proof.heads...)}
	result.HistoryCompatibilityVerified = true
	result.CurrentEffect = &contract.WriterCurrentEffect{State: "unavailable", ObservedHeadIDs: append([]string(nil), proof.heads...), Scope: "complete-captured-known-model-graph"}
	if current != nil { result.CurrentEffect.DocumentChangeID = current.ChangeId() }
	if proof.effect != nil {
		result.State, result.VerifiedACK, result.MatchedRecordEffectVerified = "verified-row-header-commit", true, true
		// A document whose last applied native change is not a current head is
		// not enough for a current-state claim, even if its row looks correct.
		for _, head := range proof.heads {
			if len(proof.heads) == 1 && current != nil && current.ChangeId() == head {
				result.CurrentEffect.State = "not-current"
				if proof.effect.MatchesCurrentModels(current) { result.CurrentEffect.State = "verified-current" }
				break
			}
		}
	}
	return result, nil
}
