package smartblock

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"slices"
	"sync"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

var errManagedTableApply = errors.New("Heart table intent: original private single Apply required")

// managedTableApply is not an owner/admission token. It only transports an
// already admitted immutable intention through exactly one original Apply.
// No exported constructor, ApplyFlag, State setter, RPC, or public writer can
// supply it. The future writer still needs the separate original full-session,
// current ACL, complete history/unknown-model and exact-effect admission.
type managedTableApply struct {
	mu        sync.Mutex
	owner     *smartBlock
	candidate *state.State
	request   []byte
	intent    *pb.ManagedTableIntent
	capture   managedtablecontract.IntentCapture
	history   managedTableHistoryCurrent
	effect    *state.ManagedTableRowHeaderEffect
	consumed  bool
}

// Caller must hold the original SmartBlock/tree lock, but not an ACL read lock:
// the unchanged Apply/AddContent path takes its own original ACL lock.
func newManagedTableApply(sb *smartBlock, candidate *state.State, retainedRequest []byte, history managedTableHistoryCurrent, effect *state.ManagedTableRowHeaderEffect) (*managedTableApply, error) {
	intent, capture, err := managedtablecontract.IntentForRetainedRequest(retainedRequest)
	if err != nil {
		return nil, err
	}
	if err := validateManagedTableApplyOwner(sb, candidate, capture); err != nil {
		return nil, err
	}
	if effect == nil || !originalManagedPointer(history, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableHistoryCompatibility") { return nil, errManagedTableApply }
	if err := history.RequireCurrent(sb.source, retainedRequest); err != nil { return nil, err }
	return &managedTableApply{
		owner: sb, candidate: candidate, request: bytes.Clone(retainedRequest),
		intent: managedtablecontract.CloneIntent(intent), capture: capture, history: history, effect: effect,
	}, nil
}

func validateManagedTableApplyOwner(sb *smartBlock, candidate *state.State, capture managedtablecontract.IntentCapture) error {
	if err := validateManagedTableOwner(sb, capture); err != nil { return err }
	if candidate == nil || candidate.ParentState() != sb.Doc || candidate.RootId() != sb.Id() || candidate.ParentState().Pick(capture.TableID) == nil { return errManagedTableApply }
	return nil
}

func validateManagedTableOwner(sb *smartBlock, capture managedtablecontract.IntentCapture) error {
	if sb == nil || sb.Doc == nil || sb.ObjectTree == nil || sb.source == nil ||
		sb.IsDeleted() || sb.IsClosing() || sb.source.ReadOnly() || capture.ObjectID != sb.Id() || capture.RootID != sb.ObjectTree.Id() ||
		capture.SpaceID != sb.SpaceID() || sb.source.Id() != sb.Id() || sb.source.SpaceID() != sb.SpaceID() ||
		sb.currentParticipantId != domain.NewParticipantId(capture.SpaceID, capture.AccountID) {
		return errManagedTableApply
	}
	header := sb.ObjectTree.Header()
	if header == nil || header.Id != capture.RootID || len(header.RawChange) == 0 {
		return errManagedTableApply
	}
	digest := sha256.Sum256(header.RawChange)
	if hex.EncodeToString(digest[:]) != capture.RootSHA256 {
		return errManagedTableApply
	}
	expected, current := append([]string(nil), capture.ExpectedHeadIDs...), append([]string(nil), sb.ObjectTree.Heads()...)
	slices.Sort(expected)
	slices.Sort(current)
	if !slices.Equal(expected, current) {
		return errManagedTableApply
	}
	acl := sb.ObjectTree.AclList()
	if acl == nil {
		return errManagedTableApply
	}
	acl.RLock()
	defer acl.RUnlock()
	currentState := acl.AclState()
	if currentState == nil || currentState.Key() == nil ||
		currentState.Key().GetPublic().Account() != capture.AccountID ||
		!currentState.Permissions(currentState.Key().GetPublic()).CanWrite() {
		return errManagedTableApply
	}
	return nil
}

func (pending *managedTableApply) consume(sb *smartBlock, candidate *state.State) (*pb.ManagedTableIntent, error) {
	if pending == nil {
		return nil, errManagedTableApply
	}
	pending.mu.Lock()
	defer pending.mu.Unlock()
	if pending.consumed {
		return nil, errManagedTableApply
	}
	// Even an owner/CAS refusal consumes this particular handoff. Reusing its
	// input after uncertainty must take the original history/status route, never
	// quietly obtain another Apply attempt from a surviving State pointer.
	pending.consumed = true
	if pending.owner != sb || pending.candidate != candidate {
		return nil, errManagedTableApply
	}
	if err := validateManagedTableApplyOwner(sb, candidate, pending.capture); err != nil {
		return nil, err
	}
	if pending.effect == nil || !originalManagedPointer(pending.history, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableHistoryCompatibility") { return nil, errManagedTableApply }
	if err := pending.history.RequireCurrent(sb.source, pending.request); err != nil { return nil, err }
	digest := sha256.Sum256(pending.request)
	if pending.intent == nil || !bytes.Equal(digest[:], pending.intent.RequestSha256) {
		return nil, errManagedTableApply
	}
	if err := managedtablecontract.ValidateIntent(pending.intent); err != nil {
		return nil, err
	}
	return managedtablecontract.CloneIntent(pending.intent), nil
}

// There is intentionally no public caller in this source slice. This is the
// original Apply with its default restrictions/hooks/current native signing and
// persistence; no flags can suppress those gates. A nil error is not an ACK.
func (sb *smartBlock) applyManagedTableIntent(candidate *state.State, pending *managedTableApply) error {
	intent, err := pending.consume(sb, candidate)
	if err != nil {
		return err
	}
	return sb.applyWithManagedTableIntent(candidate, intent, pending.effect)
}
