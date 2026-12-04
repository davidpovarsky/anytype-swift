package smartblock

import (
	"context"
	"reflect"
	"slices"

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
