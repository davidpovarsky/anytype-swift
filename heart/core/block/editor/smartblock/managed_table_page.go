package smartblock

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"reflect"
	"slices"

	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/gogo/protobuf/proto"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/source"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	coresb "github.com/anyproto/anytype-heart/pkg/lib/core/smartblock"
	"github.com/anyproto/anytype-heart/pkg/lib/localstore/objectstore/spaceindex"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/util/internalflag"
)

type managedPageDataviewHooks struct {
	owner *smartBlock
	provider spaceindex.Store
	receiver any
	count int
}

// This slot belongs to the actual original SmartBlock. It is neither a durable
// journal nor a replacement for the host's existing exact-byte outbox. The
// attempted phase survives every Apply error; only verified signed resolution
// permits a later different operation to replace it.
type managedTablePendingCapture struct {
	input, request []byte
	operationID string
	application *app.App
	sessions session.Service
	tokenDigest [sha256.Size]byte
	page any
	source source.Source
	tree objecttree.ObjectTree
	phase string
}

func (pending *managedTablePendingCapture) consumeOnce(raw []byte) error {
	if pending == nil { return contract.ErrWriterCaptureUnavailable }
	if !bytes.Equal(pending.request, raw) { return contract.ErrWriterCollision }
	if pending.phase != "captured" { return contract.ErrWriterCaptureUnavailable }
	pending.phase = "attempted"
	return nil
}

func (pending *managedTablePendingCapture) discardable(raw []byte) error {
	if pending == nil { return contract.ErrWriterCaptureUnavailable }
	if !bytes.Equal(pending.request, raw) { return contract.ErrWriterCollision }
	if pending.phase != "captured" { return contract.ErrWriterPending }
	return nil
}

func (pending *managedTablePendingCapture) retainedCapture(input []byte) ([]byte, error) {
	if pending == nil { return nil, contract.ErrWriterCaptureUnavailable }
	if !bytes.Equal(pending.input, input) { return nil, contract.ErrWriterCollision }
	if pending.phase != "captured" { return nil, contract.ErrWriterCaptureUnavailable }
	return bytes.Clone(pending.request), nil
}

// ManagedTablePageBridge has no public fields and is made only for the actual
// private owner embedded in an original Page. Its methods require the native
// application-created full-session binding and the original owner lock.
type ManagedTablePageBridge struct {
	owner *smartBlock
	page any
	source source.Source
	tree objecttree.ObjectTree
}

type managedTableReadbackCurrent interface {
	RequireCurrent(source.Source, []byte) error
	Result(source.Source, []byte, *state.State) (*contract.WriterResult, error)
}

func OriginalManagedTablePage(owner SmartBlock, page any) (*ManagedTablePageBridge, error) {
	sb, ok := owner.(*smartBlock)
	if !ok || sb == nil || sb.source == nil || sb.ObjectTree == nil ||
		!originalManagedPointer(page, "github.com/anyproto/anytype-heart/core/block/editor", "Page") { return nil, contract.ErrWriterBinding }
	return &ManagedTablePageBridge{owner: sb, page: page, source: sb.source, tree: sb.ObjectTree}, nil
}

func (bridge *ManagedTablePageBridge) Source() source.Source {
	if bridge == nil { return nil }
	return bridge.source
}

// RequireCurrent checks live native ownership/permission only. These fresh
// heads do not replace the captured CAS used by CommitCapture/Apply below.
func (bridge *ManagedTablePageBridge) RequireCurrent(binding contract.WriterSessionBinding, scope contract.WriterScope) error {
	if err := contract.RequireOriginalWriterSession(binding); err != nil { return err }
	if bridge == nil || bridge.owner == nil || bridge.owner.source != bridge.source || bridge.owner.ObjectTree != bridge.tree ||
		bridge.owner.Id() != scope.ObjectID || bridge.owner.SpaceID() != scope.SpaceID || bridge.owner.RootId() != scope.ObjectID { return contract.ErrWriterBinding }
	if !originalManagedPointer(bridge.source, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "treeSource") { return contract.ErrWriterBinding }
	actualSource, ok := bridge.source.(interface { ManagedTableWriterTreeCurrent(objecttree.ObjectTree) error })
	if !ok { return contract.ErrWriterBinding }
	if err := actualSource.ManagedTableWriterTreeCurrent(bridge.tree); err != nil { return err }
	header := bridge.tree.Header()
	if header == nil || header.Id != scope.ObjectID || len(header.RawChange) == 0 || len(header.RawChange) > contract.MaximumWriterNativeRootBytes { return contract.ErrWriterBinding }
	digest := sha256.Sum256(header.RawChange)
	return validateManagedTableOwner(bridge.owner, contract.IntentCapture{AccountID: scope.AccountID, SpaceID: scope.SpaceID,
		ObjectID: scope.ObjectID, RootID: header.Id, RootSHA256: hex.EncodeToString(digest[:]), ExpectedHeadIDs: bridge.tree.Heads(), TableID: scope.TableID})
}

func (pending *managedTablePendingCapture) matches(bridge *ManagedTablePageBridge, binding contract.WriterSessionBinding, requireToken bool) bool {
	return pending != nil && bridge != nil && pending.page == bridge.page && pending.source == bridge.source && pending.tree == bridge.tree &&
		pending.application == binding.NativeTableApplication() && pending.sessions == binding.NativeTableSessions() &&
		(!requireToken || pending.tokenDigest == binding.NativeTableTokenDigest())
}

func (bridge *ManagedTablePageBridge) PrepareCapture(binding contract.WriterSessionBinding, call contract.WriterCall) ([]byte, bool, error) {
	if call.Action() != contract.WriterCapture { return nil, false, contract.ErrIntent }
	if err := bridge.RequireCurrent(binding, call.Scope()); err != nil { return nil, false, err }
	input := call.Capture()
	if pending := bridge.owner.managedTableCapture; pending != nil {
		if pending.operationID == input.OperationID {
			if !bytes.Equal(pending.input, call.Raw()) { return nil, false, contract.ErrWriterCollision }
			// A CURRENT Full writer on this same app/service/Page may retrieve
			// lost unattempted bytes for explicit discard. The stored token is
			// never rebound: ReadyApply still requires the original token.
			if !pending.matches(bridge, binding, false) { return nil, false, contract.ErrWriterBinding }
			raw, err := pending.retainedCapture(call.Raw())
			return raw, err == nil, err
		}
		if pending.phase != "resolved" { return nil, false, contract.ErrWriterPending }
	}
	if err := bridge.owner.requireManagedPageProviders(); err != nil { return nil, false, err }
	parent, ok := bridge.owner.Doc.(*state.State)
	if !ok { return nil, false, errManagedTableApply }
	comparisons, err := state.CaptureManagedTableModelComparisons(parent)
	if err != nil { return nil, false, err }
	header := bridge.tree.Header()
	digest := sha256.Sum256(header.RawChange)
	raw, err := contract.EncodeCapturedRowHeader(input, header.Id, hex.EncodeToString(digest[:]), bridge.tree.Heads(), comparisons)
	if err != nil { return nil, false, err }
	_, capture, err := contract.IntentForRetainedRequest(raw)
	if err != nil { return nil, false, err }
	if _, err = state.CaptureManagedTableRowHeaderEffect(parent, capture); err != nil { return nil, false, err }
	result, err := capturedManagedTableResult(raw)
	if err != nil { return nil, false, err }
	encoded, err := json.Marshal(result)
	if err != nil || len(encoded) > contract.MaximumWriterResultBytes { return nil, false, contract.ErrIntent }
	return raw, false, nil
}

func capturedManagedTableResult(raw []byte) (*contract.WriterResult, error) {
	result, err := contract.NewWriterResult("captured", raw)
	if err != nil { return nil, err }
	result.RetainedRequest = bytes.Clone(raw)
	return result, nil
}

// CommitCapture repeats exact native CAS/model/history checks after releasing
// the tree for the original history read. It never re-encodes the retained bytes.
func (bridge *ManagedTablePageBridge) CommitCapture(binding contract.WriterSessionBinding, call contract.WriterCall, raw []byte, proof managedTableHistoryCurrent) (*contract.WriterResult, error) {
	if err := bridge.RequireCurrent(binding, call.Scope()); err != nil { return nil, err }
	_, capture, err := contract.IntentForRetainedRequest(raw)
	if err != nil || call.Action() != contract.WriterCapture || call.Capture().OperationID != capture.OperationID { return nil, contract.ErrIntent }
	operation, err := contract.DecodeRowHeaderOperation(capture.OperationBytes)
	input := call.Capture()
	if err != nil || input.AccountID != capture.AccountID || input.SpaceID != capture.SpaceID || input.ObjectID != capture.ObjectID ||
		input.TableID != capture.TableID || input.RowID != operation.RowID || input.IsHeader != operation.IsHeader { return nil, contract.ErrWriterCollision }
	if err = validateManagedTableOwner(bridge.owner, capture); err != nil { return nil, err }
	if !originalManagedPointer(proof, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableHistoryCompatibility") { return nil, contract.ErrWriterBinding }
	if err = proof.RequireCurrent(bridge.source, raw); err != nil { return nil, err }
	parent, ok := bridge.owner.Doc.(*state.State)
	if !ok { return nil, errManagedTableApply }
	if _, err = state.CaptureManagedTableRowHeaderEffect(parent, capture); err != nil { return nil, err }
	if err = bridge.owner.requireManagedPageProviders(); err != nil { return nil, err }
	if pending := bridge.owner.managedTableCapture; pending != nil && pending.phase != "resolved" { return nil, contract.ErrWriterPending }
	bridge.owner.managedTableCapture = &managedTablePendingCapture{input: call.Raw(), request: bytes.Clone(raw), operationID: capture.OperationID,
		application: binding.NativeTableApplication(), sessions: binding.NativeTableSessions(), tokenDigest: binding.NativeTableTokenDigest(),
		page: bridge.page, source: bridge.source, tree: bridge.tree, phase: "captured"}
	return capturedManagedTableResult(raw)
}

func (bridge *ManagedTablePageBridge) RetainedCapture(binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	raw, existing, err := bridge.PrepareCapture(binding, call)
	if err != nil { return nil, err }
	if !existing { return nil, contract.ErrWriterCaptureUnavailable }
	return capturedManagedTableResult(raw)
}

// ReadyApply returns false for an already attempted exact request. That path
// can only read status. A cold owner has no pending authority and refuses Apply.
func (bridge *ManagedTablePageBridge) ReadyApply(binding contract.WriterSessionBinding, raw []byte) (bool, error) {
	_, capture, err := contract.IntentForRetainedRequest(raw)
	if err != nil { return false, err }
	if err = bridge.RequireCurrent(binding, contract.WriterScope{AccountID: capture.AccountID, SpaceID: capture.SpaceID, ObjectID: capture.ObjectID, TableID: capture.TableID}); err != nil { return false, err }
	pending := bridge.owner.managedTableCapture
	if pending == nil { return false, contract.ErrWriterCaptureUnavailable }
	if pending.operationID != capture.OperationID || !bytes.Equal(pending.request, raw) { return false, contract.ErrWriterCollision }
	if !pending.matches(bridge, binding, true) { return false, contract.ErrWriterBinding }
	return pending.phase == "captured", nil
}

func (bridge *ManagedTablePageBridge) Apply(binding contract.WriterSessionBinding, raw []byte, proof managedTableHistoryCurrent) (bool, error) {
	ready, err := bridge.ReadyApply(binding, raw)
	if err != nil { return false, err }
	if !ready { return false, contract.ErrWriterCaptureUnavailable }
	if !originalManagedPointer(proof, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableHistoryCompatibility") { return false, contract.ErrWriterBinding }
	if err = proof.RequireCurrent(bridge.source, raw); err != nil { return false, err }
	// Consume BEFORE even the original NewState/command preflight. Every error
	// after this line remains attempted/uncertain; no rollback/retry is inferred.
	if err = bridge.owner.managedTableCapture.consumeOnce(raw); err != nil { return false, err }
	return true, bridge.owner.applyManagedTableRowHeader(binding.NativeTableEventContext(), raw, proof)
}

func (bridge *ManagedTablePageBridge) DiscardCapture(binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	if call.Action() != contract.WriterDiscard { return nil, contract.ErrIntent }
	if err := bridge.RequireCurrent(binding, call.Scope()); err != nil { return nil, err }
	pending := bridge.owner.managedTableCapture
	if err := pending.discardable(call.Raw()); err != nil { return nil, err }
	// A different CURRENT Full session may cancel an unattempted capture, but
	// cannot obtain Apply authority. Same original app/Page/source remains exact.
	if !pending.matches(bridge, binding, false) { return nil, contract.ErrWriterBinding }
	result, err := contract.NewWriterResult("capture-discarded", pending.request)
	if err != nil { return nil, err }
	bridge.owner.managedTableCapture = nil
	return result, nil
}

func (bridge *ManagedTablePageBridge) FinishReadback(binding contract.WriterSessionBinding, call contract.WriterCall, proof managedTableReadbackCurrent) (*contract.WriterResult, error) {
	if err := bridge.RequireCurrent(binding, call.Scope()); err != nil { return nil, err }
	if !originalManagedPointer(proof, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableReadback") { return nil, contract.ErrWriterBinding }
	parent, ok := bridge.owner.Doc.(*state.State)
	if !ok { return nil, errManagedTableApply }
	result, err := proof.Result(bridge.source, call.Raw(), parent)
	if err != nil { return nil, err }
	if pending := bridge.owner.managedTableCapture; pending != nil && result.VerifiedACK && bytes.Equal(pending.request, call.Raw()) && pending.matches(bridge, binding, false) {
		pending.phase = "resolved"
	}
	return result, nil
}

type managedPageRowHeaderCommand struct {
	owner *smartBlock
	receiver any
	call func(*state.State, pb.RpcBlockTableRowSetHeaderRequest) error
}

type managedPageTextHook struct {
	owner *smartBlock
	provider spaceindex.Store
	receiver any
	idle func() bool
}

// Original text batching owns its timer and pending state. Under the existing
// SmartBlock lock this predicate reads that actual field without flushing,
// canceling or adopting it. Preserve all three original hook registrations.
func RegisterOriginalPageTextHook(owner SmartBlock, provider spaceindex.Store, receiver any, flush HookCallback, idle func() bool) {
	sb, original := owner.(*smartBlock)
	eligible := original && sb != nil && sb.managedPageText == nil && len(sb.hooks[HookOnNewState]) == 0 &&
		originalManagedPointer(receiver, "github.com/anyproto/anytype-heart/core/block/editor/stext", "textImpl") && flush != nil && idle != nil
	owner.AddHook(flush, HookOnNewState, HookOnClose, HookOnBlockClose)
	if eligible { sb.managedPageText = &managedPageTextHook{owner: sb, provider: provider, receiver: receiver, idle: idle} }
}

// RegisterOriginalPageDataviewHooks is internal constructor plumbing. It runs
// the same two AddHook calls as NewDataview used before this change. The record
// is neither a capability nor an Apply entry. A mock/foreign owner keeps its
// historical hooks but can never acquire this private original-owner record.
func RegisterOriginalPageDataviewHooks(owner SmartBlock, provider spaceindex.Store, receiver any, check, inject HookCallback) {
	sb, original := owner.(*smartBlock)
	eligible := original && sb != nil && sb.managedPageDataview == nil && len(sb.hooks[HookBeforeApply]) == 0 &&
		originalManagedPointer(receiver, "github.com/anyproto/anytype-heart/core/block/editor/dataview", "sdataview") && check != nil && inject != nil
	owner.AddHook(check, HookBeforeApply)
	owner.AddHook(inject, HookBeforeApply)
	if eligible {
		sb.managedPageDataview = &managedPageDataviewHooks{owner: sb, provider: provider, receiver: receiver, count: len(sb.hooks[HookBeforeApply])}
	}
}

// The only production call site is the original TableEditor constructor, with
// its actual receiver and bound RowSetHeader method. No command or callback is
// supplied by a retained request or public API.
func RegisterOriginalPageRowHeader(owner SmartBlock, receiver any, command func(*state.State, pb.RpcBlockTableRowSetHeaderRequest) error) {
	if sb, ok := owner.(*smartBlock); ok && sb != nil && sb.managedPageRowHeader == nil && command != nil &&
		originalManagedPointer(receiver, "github.com/anyproto/anytype-heart/core/block/editor/table", "editor") {
		sb.managedPageRowHeader = &managedPageRowHeaderCommand{owner: sb, receiver: receiver, call: command}
	}
}

// Exact concrete native types, not function names or matching method sets.
// These objects are private package implementations made by the original
// constructors; a provider wrapper or test double cannot satisfy the fence.
func originalManagedPointer(value any, packagePath, name string) bool {
	t := reflect.TypeOf(value)
	return t != nil && t.Kind() == reflect.Pointer && !reflect.ValueOf(value).IsNil() && t.Elem().PkgPath() == packagePath && t.Elem().Name() == name
}

type managedTableHistoryCurrent interface {
	RequireCurrent(source.Source, []byte) error
}

// This remains an unexported, unwired owner implementation: no RPC, public
// writer selection or full-session bypass is added. Its eventual original
// full-session caller must hold the original loaded SmartBlock/tree lock, but
// no ACL lock. History is read separately under its own original locks.
func (sb *smartBlock) applyManagedTableRowHeader(ctx session.Context, retainedRequest []byte, history managedTableHistoryCurrent) error {
	_, capture, err := contract.IntentForRetainedRequest(retainedRequest)
	if err != nil { return err }
	if err = validateManagedTableOwner(sb, capture); err != nil { return err }
	if err = sb.requireManagedPageProviders(); err != nil { return err }
	if !originalManagedPointer(history, "github.com/anyproto/anytype-heart/core/block/source/sourceimpl", "ManagedTableHistoryCompatibility") { return errManagedTableApply }
	if err = history.RequireCurrent(sb.source, retainedRequest); err != nil { return err }
	parent, ok := sb.Doc.(*state.State)
	if !ok { return errManagedTableApply }
	effect, err := state.CaptureManagedTableRowHeaderEffect(parent, capture)
	if err != nil { return err }
	operation, err := contract.DecodeRowHeaderOperation(capture.OperationBytes)
	if err != nil { return err }
	for _, id := range []string{operation.RowID, capture.TableID} {
		block := parent.Pick(id)
		if block == nil || (block.Model().Restrictions != nil && block.Model().Restrictions.Edit) { return errManagedTableApply }
	}
	// All unknown providers, hooks, history and model effects have refused
	// before this first original child creation. The exact native command runs.
	candidate := sb.NewStateCtx(ctx)
	if err = sb.managedPageRowHeader.call(candidate, pb.RpcBlockTableRowSetHeaderRequest{TargetId: operation.RowID, IsHeader: operation.IsHeader}); err != nil { return err }
	if err = effect.CheckOriginalCommand(candidate); err != nil { return err }
	pending, err := newManagedTableApply(sb, candidate, retainedRequest, history, effect)
	if err != nil { return err }
	return sb.applyManagedTableIntent(candidate, pending)
}

func (sb *smartBlock) requireManagedPageProviders() error {
	if sb == nil || sb.Doc == nil || sb.source == nil || sb.Type() != coresb.SmartBlockTypePage || !sb.enableLayouts || sb.includeRelationObjectsAsDependents ||
		len(sb.hooks[HookOnNewState]) != 1 || len(sb.hooks[HookAfterApply]) != 0 ||
		sb.managedPageText == nil || sb.managedPageText.owner != sb || sb.managedPageText.idle == nil ||
		sb.managedPageDataview == nil || sb.managedPageDataview.owner != sb || sb.managedPageDataview.count != 2 || len(sb.hooks[HookBeforeApply]) != 2 ||
		sb.managedPageRowHeader == nil || sb.managedPageRowHeader.owner != sb || sb.managedPageRowHeader.call == nil { return errManagedTableApply }
	if !originalManagedPointer(sb.spaceIndex, "github.com/anyproto/anytype-heart/pkg/lib/localstore/objectstore/spaceindex", "dsObjectStore") ||
		sb.managedPageDataview.provider != sb.spaceIndex || sb.managedPageText.provider != sb.spaceIndex ||
		!originalManagedPointer(sb.space, "github.com/anyproto/anytype-heart/space/clientspace", "space") ||
		!originalManagedPointer(sb.formatFetcher, "github.com/anyproto/anytype-heart/core/relationutils/formatfetcher", "formatFetcher") ||
		!originalManagedPointer(sb.space.TreeBuilder(), "github.com/anyproto/any-sync/commonspace/objecttreebuilder", "treeBuilder") { return errManagedTableApply }
	if sb.spaceIndex.SpaceId() != sb.SpaceID() || sb.space.Id() != sb.SpaceID() || !sb.managedPageText.idle() { return errManagedTableApply }
	parent, ok := sb.Doc.(*state.State)
	if !ok || parent.ParentState() != nil || parent.IsTheHeaderChange() || parent.ObjectTypeKey() != bundle.TypeKeyPage || len(parent.ObjectTypeKeys()) != 1 ||
		parent.GetFileInfo().FileId != "" || len(parent.GetFileInfo().EncryptionKeys) != 0 || parent.Details().GetBool(bundle.RelationKeyHasChat) ||
		parent.UniqueKeyInternal() != "" { return errManagedTableApply }
	flags := internalflag.NewFromState(parent)
	if flags.Has(model.InternalFlag_editorDeleteEmpty) || flags.Has(model.InternalFlag_editorSelectType) || flags.Has(model.InternalFlag_editorSelectTemplate) { return errManagedTableApply }
	if err := sb.Restrictions().Object.Check(model.Restrictions_Blocks); err != nil { return err }
	// Bundled formats return before formatFetcher's subscription creation path.
	// Unproved/custom/Torah relation formats keep this tranche read-only.
	for _, key := range parent.AllRelationKeys() { if _, err := bundle.GetRelationFormat(key); err != nil { return errManagedTableApply } }
	// The original native derivation only builds a detached signed root payload:
	// it does not call PutTree/CreateTreeObject. Require the already loaded type
	// cache so resolveLayout cannot reach another object-store provider.
	typeID, err := sb.space.GetTypeIdByKey(context.Background(), bundle.TypeKeyPage)
	if err != nil || typeID == "" || typeID != parent.LocalDetails().GetString(bundle.RelationKeyType) || sb.lastDepDetails[typeID] == nil { return errManagedTableApply }
	return nil
}

// This finite list is the exact ordinary Page local/derived result of the
// retained original injectDerivedDetails/resolveLayout methods. Every other
// local field must remain equal. Canonical details/relations/models are checked
// separately by the original State effect fence.
func (sb *smartBlock) requireManagedDerivedDetails(candidate *state.State) error {
	allowed := []domain.RelationKey{bundle.RelationKeyId, bundle.RelationKeySpaceId, bundle.RelationKeyType,
		bundle.RelationKeyFileSyncStatus, bundle.RelationKeyRestrictions, bundle.RelationKeyIsReadonly,
		bundle.RelationKeySnippet, bundle.RelationKeyIsDeleted, bundle.RelationKeyLinks,
		bundle.RelationKeyMentions, bundle.RelationKeyBacklinks, bundle.RelationKeyResolvedLayout}
	before, after := sb.Doc.LocalDetails(), candidate.LocalDetails()
	for _, details := range []*domain.Details{before, after} {
		for key := range details.IterateKeys() {
			if !slices.Contains(allowed, key) && !before.Get(key).Equal(after.Get(key)) { return errManagedTableApply }
		}
	}
	for _, key := range candidate.AllRelationKeys() { if _, err := bundle.GetRelationFormat(key); err != nil { return errManagedTableApply } }
	if after.GetString(bundle.RelationKeyId) != sb.Id() || after.GetString(bundle.RelationKeySpaceId) != sb.SpaceID() ||
		after.GetString(bundle.RelationKeyType) != before.GetString(bundle.RelationKeyType) ||
		after.GetString(bundle.RelationKeySnippet) != candidate.Snippet() ||
		!after.Get(bundle.RelationKeyRestrictions).Equal(sb.Restrictions().Object.ToValue()) { return errManagedTableApply }
	// Row ordering may change the order of links/mentions, but cannot add or
	// remove a linked object and trigger the original post-Apply GC path.
	for _, key := range []domain.RelationKey{bundle.RelationKeyLinks, bundle.RelationKeyMentions} {
		left, right := append([]string(nil), before.GetStringList(key)...), append([]string(nil), after.GetStringList(key)...)
		slices.Sort(left); slices.Sort(right)
		if !slices.Equal(left, right) { return errManagedTableApply }
	}
	if !proto.Equal(candidate.Details().ToProto(), sb.Doc.Details().ToProto()) { return errManagedTableApply }
	return nil
}

// recoveryForDiscard reads the actual existing slot after native owner admission.
// It never changes a phase, token, request, pointer, head or lease, including on
// absence or an unresolved attempt. Its captured bytes are detached from the slot.
func (pending *managedTablePendingCapture) recoveryForDiscard(input []byte, operationID string) (string, []byte, error) {
	if pending == nil {
		return contract.CaptureRetrievalUnavailable, nil, nil
	}
	if pending.operationID != operationID || !bytes.Equal(pending.input, input) {
		return "", nil, contract.ErrWriterCollision
	}
	switch pending.phase {
	case "captured":
		raw, err := pending.retainedCapture(input)
		if err != nil {
			return "", nil, err
		}
		return contract.CaptureRetrievedForDiscard, raw, nil
	case "attempted":
		return contract.CaptureRetrievalPending, nil, nil
	case "resolved":
		return contract.CaptureRetrievalUnavailable, nil, nil
	default:
		return "", nil, contract.ErrWriterBinding
	}
}

// RetrieveCaptureForDiscard is called only while the original loaded Page lock
// is held. It intentionally bypasses PrepareCapture/RetainedCapture, whose old
// capture path can create a candidate when no pending slot exists. Another
// currently admitted Full token may read exact bytes for discard/status; the
// original retained token and ReadyApply predicate remain untouched.
func (bridge *ManagedTablePageBridge) RetrieveCaptureForDiscard(binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if err := bridge.RequireCurrent(binding, call.Scope()); err != nil {
		return nil, err
	}
	pending := bridge.owner.managedTableCapture
	if pending != nil && !pending.matches(bridge, binding, false) {
		return nil, contract.ErrWriterBinding
	}
	state, raw, err := pending.recoveryForDiscard(call.Raw(), call.Capture().OperationID)
	if err != nil {
		return nil, err
	}
	result, err := contract.NewCaptureRecoveryResult(call, state, raw)
	if err != nil {
		return nil, err
	}
	if bridge.owner.managedTableCapture != pending {
		return nil, contract.ErrWriterBinding
	}
	if err = bridge.RequireCurrent(binding, call.Scope()); err != nil {
		return nil, err
	}
	return result, nil
}
