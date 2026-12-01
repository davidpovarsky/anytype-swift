package spaceobjects

import (
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	typetype "github.com/anyproto/any-sync-sdk/internal/types/type"
)

// Native root and current custom-owner checks precede this closed batch gate.
// General object/record writes cannot select the prepared part policy.
func (v lockedReadView) validateNativePartChange(ch *crdt.Change, rootKind string) error {
	if ch.Dataset != typetype.DatasetDefs || rootKind != "type" || len(ch.Records) == 0 || len(ch.Records) > 2048 || ch.NativeDefinitionValidation == nil {
		return crdt.ErrValidation
	}
	kind, err := v.definitionKind(v.carrier.Id())
	if err != nil {
		return err
	}
	if kind != "type" {
		return crdt.ErrValidation
	}
	for i, r := range ch.Records {
		if !r.Upsert || len(r.Ops) != 1 || r.Ops[0].Type != crdt.OpSet || len(r.Ops[0].Path) != 0 || r.Ops[0].Payload == nil || r.Ops[0].Payload.Type() != anyenc.TypeObject {
			return crdt.ErrValidation
		}
		definition := r.Ops[0].Payload.GetString(typetype.DefFieldDef)
		if i == 0 {
			if definition != typetype.DefKindPart || r.Id == "" {
				return crdt.ErrValidation
			}
			continue
		}
		switch definition {
		case typetype.DefKindDataset:
			if r.Id == "" {
				return crdt.ErrValidation
			}
		case typetype.DefKindField, typetype.DefKindIndex:
			if r.Id != "" {
				return crdt.ErrValidation
			}
		default:
			return crdt.ErrValidation
		}
	}
	return nil
}
