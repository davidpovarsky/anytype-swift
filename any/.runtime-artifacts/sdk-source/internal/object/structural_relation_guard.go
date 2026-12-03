package object

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

func (o *Object) structuralRelationCheckPayload(ctx context.Context, tree objecttree.ObjectTree,
	author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	if tree.ChangeInfo().ChangeType == commitguard.ManagedSourceDocumentChangeType {
		witness, err := o.structuralManagedSourceWitness(ctx, tree)
		if err != nil {
			return err
		}
		return commitguard.CheckManagedSourceStructuralRelationPayload(ctx, tree, author, witness, raw, payload, timestamp)
	}
	return commitguard.CheckManagedStructuralRelationPayload(ctx, tree, author, raw, payload, timestamp)
}

// Only a fully bound relation request selects this path. Generic structural
// callers retain the original dataset allowlist and exact prepared context.
func (o *Object) structuralEditorRequestPreparedContext(ctx context.Context, tree objecttree.ObjectTree,
	author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId, request StructuralEditorGroupRequest) (context.Context, *commitguard.Guard, error) {
	if request.grammar != structuralRelationValueGroup {
		return o.structuralPreparedContext(ctx, tree, author, raw, request.HistoryLimits)
	}
	in, err := structuralRelationIntent(request.richIntent)
	if err != nil || request.relation == nil || !request.relation.locked {
		return nil, nil, ErrStructuralRelationValue
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).Unmarshall(raw, true)
	if err != nil || change == nil || change.DataType != "objects" || change.Identity == nil || !change.Identity.Equals(author) {
		return nil, nil, ErrStructuralRelationValue
	}
	if _, err = structuralRelationPayloadMatches(in, change.Data); err != nil {
		return nil, nil, err
	}
	// The original Group preflight already checks the entire future complete
	// history and unchanged protected editor rows/effects. Source-v1 additionally
	// repeats its original full witness and stricter 2048-node final bound here.
	if tree.ChangeInfo().ChangeType == commitguard.ManagedSourceDocumentChangeType {
		witness, err := o.structuralManagedSourceWitness(ctx, tree)
		if err != nil {
			return nil, nil, err
		}
		return commitguard.ManagedSourceStructuralRelationPreparedContext(ctx, tree, author, witness, raw, change.Data, change.Timestamp)
	}
	return commitguard.ManagedStructuralRelationPreparedContext(ctx, tree, author, raw, change.Data, change.Timestamp)
}
