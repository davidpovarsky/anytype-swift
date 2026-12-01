package object

import (
	"context"
	"encoding/json"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

type structuralHistoryCoverage struct {
	activation string
	ancestors  []string
}

// This is the original structural group future-window calculation, shared by
// the managed seed/epoch boundary. The existing group passes the same original
// prefix/epoch coverage vectors. This helper computes size DATA only; it does
// not publish a digest, projection, authority, native order or acknowledgement.
func structuralPreparedHistoryFits(history StructuralHistorySnapshot, raw, plain []byte,
	native structural.NativeCausalNode, limits StructuralHistoryLimits, coverages []structuralHistoryCoverage) error {
	if !limits.valid() || len(history.Records) == 0 || len(history.Records) >= limits.Nodes || len(coverages) == 0 {
		return ErrStructuralHistoryBound
	}
	total := 0
	charge := func(raw, plain []byte, node structural.NativeCausalNode, root bool) error {
		if len(raw) == 0 || len(raw) > limits.RawChangeBytes || len(node.Parents) > limits.Parents {
			return ErrStructuralHistoryBound
		}
		used := len(raw)
		if !root {
			codecBytes, err := structuralHistoryPayloadCharge(plain, limits.RawChangeBytes)
			if err != nil {
				return err
			}
			used += len(plain) + codecBytes + len(node.ChangeID) + len(node.ACLHeadID) + len(node.DataType) + 512
			for _, parent := range node.Parents {
				used += len(parent) + 32
			}
		}
		if used > limits.TotalBytes-total {
			return ErrStructuralHistoryBound
		}
		total += used
		return nil
	}
	for _, record := range history.Records {
		if record.Node.ChangeID == native.ChangeID {
			return ErrStructuralEditorGroupRecord
		}
		if err := charge(record.Raw, record.Decrypted, record.Node, record.Root); err != nil {
			return err
		}
	}
	if err := charge(raw, plain, native, false); err != nil {
		return err
	}
	nodes := make([]structural.NativeCausalNode, 0, len(history.Records)+1)
	for _, record := range history.Records {
		node := record.Node
		node.Editor = nil
		nodes = append(nodes, node)
	}
	native.Editor = nil
	nodes = append(nodes, native)
	for _, covered := range coverages {
		input := struct {
			Scope               structural.Scope
			Activation          string
			Ancestors, Frontier []string
			Nodes               []structural.NativeCausalNode
		}{history.Scope, covered.activation, covered.ancestors, []string{native.ChangeID}, nodes}
		body, err := json.Marshal(input)
		if err != nil {
			return err
		}
		if len(body) > limits.TotalBytes-total {
			return ErrStructuralHistoryBound
		}
	}
	return nil
}

// Only new managed seed/epoch prepares use this check. An existing stored
// receipt is authenticated through its original historical path, without
// pretending that a later full structural window is still available. Existing
// encrypted preparation remains unchanged; the group keeps its original full
// future-history preflight above, plus the source-specific final native fence.
func (o *Object) structuralManagedControlFutureFits(ctx context.Context, tree objecttree.ObjectTree,
	raw *treechangeproto.RawTreeChangeWithId, limits StructuralHistoryLimits) error {
	if o.plaintextSpecFor(tree) == nil {
		return nil
	}
	if raw == nil {
		return ErrStructuralHistoryBound
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return err
	}
	if change.DataType != migrationintent.StructuralActivationDataset && change.DataType != structural.EditorEpochNativeDataType {
		return nil
	}
	if change.ReadKeyId != "" || change.Identity == nil || change.IsDerived || change.IsSnapshot ||
		!structuralHistorySameSet(change.PreviousIds, tree.Heads()) {
		return ErrStructuralHistory
	}
	if _, err = InspectManagedStructuralPayload(o.spaceId, tree.Id(), change); err != nil {
		return err
	}
	// Original full capture authenticates every current native ancestor and
	// performs separate creation-v2/source-v1 admission before its ACL lock.
	history, err := o.captureStructuralHistoryLocked(ctx, tree, tree.Id(), limits)
	if err != nil {
		return err
	}
	native := structural.NativeCausalNode{ChangeID: change.Id, Creator: change.Identity.Account(),
		ACLHeadID: change.AclHeadId, DataType: change.DataType,
		RawSHA256: structuralHistoryDigest(raw.RawChange), PayloadSHA256: structuralHistoryDigest(change.Data),
		Parents: append([]string(nil), change.PreviousIds...)}
	// The exact candidate follows every actual current head, so its future
	// ancestor set is all current records plus itself. Existing activation
	// captures cover subsets. Budget their longest actual ID as well; this is
	// a conservative size bound, never an invented native proof or digest.
	ancestors := make([]string, 0, len(history.Records)+1)
	longest := change.Id
	for _, record := range history.Records {
		ancestors = append(ancestors, record.Node.ChangeID)
		if len(record.Node.ChangeID) > len(longest) {
			longest = record.Node.ChangeID
		}
	}
	ancestors = append(ancestors, change.Id)
	sort.Strings(ancestors)
	return structuralPreparedHistoryFits(history, raw.RawChange, change.Data, native, limits,
		[]structuralHistoryCoverage{{change.Id, ancestors}, {longest, ancestors}})
}
