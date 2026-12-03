package migrationnative

import (
	"bytes"
	"encoding/json"
	"errors"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/server"
	"github.com/stretchr/testify/require"
	"testing"
)

func relationStoreService(t *testing.T, f *structuralEditorStoreFixture) space.StructuralRelationValueService {
	t.Helper()
	service, ok := f.sp.Objects().(space.StructuralRelationValueService)
	require.True(t, ok)
	return service
}

func relationStoreCapture(t *testing.T, f *structuralEditorStoreFixture, owner, property, label string, values []string) *space.StructuralRelationValueProposal {
	t.Helper()
	read := torahStoreRead(t, f)
	in := space.StructuralRelationValueCapture{Contract: space.StructuralRelationValueContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest(label), ExpectedProjectionSHA256: read.Editor.ProjectionSHA256, ExpectedNativeParents: read.Editor.NativeFrontier, Operation: space.StructuralRelationValueOperation{Kind: "set-relation-values", OwnerID: owner, PropertyID: property, Values: values}}
	proposal, err := relationStoreService(t, f).CaptureStructuralRelationValue(f.ctx, in, server.ValidateStructuralRelationValue)
	require.NoError(t, err)
	return proposal
}

// Original native reducer housekeeping is expected to advance. Every other
// captured field, including unrelated namespaces and opaque values, stays exact.
func relationStoreOtherFields(t *testing.T, before, after *anyenc.Value, owner, property, writer string) {
	t.Helper()
	// Original properties.stampModified writes these two fields at the row
	// root. Check its typed result; do not exempt any nested opaque fields.
	require.NotNil(t, after.Get("modifiedAt"))
	require.Equal(t, anyenc.TypeDateTime, after.Get("modifiedAt").Type())
	require.Equal(t, writer, after.GetString("modifiedBy"))
	root, err := before.Object()
	require.NoError(t, err)
	root.Visit(func(key []byte, value *anyenc.Value) {
		name := string(key)
		if name == "_applySeq" || name == "_addSeq" || name == "_ver" || name == "modifiedAt" || name == "modifiedBy" {
			return
		}
		if name == owner || name == "any" {
			group, e := value.Object()
			require.NoError(t, e)
			group.Visit(func(field []byte, v *anyenc.Value) {
				f := string(field)
				if name == owner && f == property {
					return
				}
				a := after.Get(name, f)
				require.NotNil(t, a)
				require.Equal(t, v.MarshalTo(nil), a.MarshalTo(nil), name+"."+f)
			})
			return
		}
		a := after.Get(name)
		require.NotNil(t, a)
		require.Equal(t, value.MarshalTo(nil), a.MarshalTo(nil), name)
	})
}

func TestStructuralRelationActualANYStoreSourceLifecycle(t *testing.T) {
	for _, authority := range []string{"creation-v2", "source-v1"} {
		t.Run(authority, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if authority == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			owner, err := f.sp.Collections().Create(f.ctx, space.CollectionCreateParams{Name: "actual relation owner"})
			require.NoError(t, err)
			property, err := f.sp.Collections().AddProperty(f.ctx, owner, space.PropertyDraft{Name: "related", Kind: space.PropertyKindArray, Items: &space.PropertyDraft{Kind: space.PropertyKindString}, Scope: space.ScopeSynced, XFormat: map[string]any{"type": "relation", "config": map[string]any{"multiple": true}, "vendor": map[string]any{"retain": "e\u0301"}}, Meta: map[string]string{"opaque": "unchanged"}})
			require.NoError(t, err)
			opaque, err := f.sp.Collections().AddProperty(f.ctx, owner, space.PropertyDraft{Name: "opaque", Kind: space.PropertyKindString})
			require.NoError(t, err)
			_, err = f.sp.Properties().AttachCollection(f.ctx, f.objectID, owner)
			require.NoError(t, err)
			_, err = f.sp.Properties().Set(f.ctx, f.objectID, owner, map[string]any{opaque: "exact unrelated e\u0301 שלום \x00"})
			require.NoError(t, err)
			f.epochInput = managedStructuralStoreSeed(t, f, "relation-"+authority)
			_, err = f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			service := relationStoreService(t, f)
			values := []string{"any://" + f.objectID, "any://" + f.objectID}
			stale := relationStoreCapture(t, f, owner, property, "relation-stale-definition-"+authority, values)
			require.Equal(t, "collection", stale.Input.Comparison.OwnerKind)
			var actualDefinition space.PropertyDef
			require.NoError(t, json.Unmarshal(stale.Input.Comparison.DefinitionCanonicalJSON, &actualDefinition))
			require.Equal(t, space.PropertyKindArray, actualDefinition.Kind)
			require.Nil(t, actualDefinition.Items, "original dynamic definition must not acquire synthesized Items")
			require.Contains(t, string(stale.Input.Comparison.DefinitionCanonicalJSON), `"Items":null`)

			require.NotEmpty(t, stale.Input.Comparison.DefinitionHeads[owner])
			require.NotContains(t, stale.Input.Comparison.DefinitionHeads, f.objectID)
			require.False(t, stale.Input.Comparison.ValuePresent)
			require.Nil(t, stale.Input.Comparison.ValueCanonical)
			err = f.sp.Collections().PatchProperty(f.ctx, owner, property, space.PropertyPatch{Set: map[string]any{"description": "actual native definition revision"}})
			require.NoError(t, err)
			_, err = service.PrepareStructuralRelationValue(f.ctx, stale.Input, server.ValidateStructuralRelationValue)
			require.Error(t, err, "an old definition revision must not authorize a first reservation")
			_, err = service.StructuralRelationValueStatus(f.ctx, stale.Input, server.ValidateStructuralRelationValue)
			require.EqualError(t, err, "migration intent: preparation not found")
			proposal := relationStoreCapture(t, f, owner, property, "relation-primary-"+authority, values)
			before := torahStoreRead(t, f)
			rowBefore, err := f.sp.Properties().Get(f.ctx, f.objectID)
			require.NoError(t, err)
			require.Equal(t, structuralStoreDigest(string(rowBefore.MarshalTo(nil))), proposal.Input.Comparison.ObjectRowSHA256)
			require.Equal(t, structuralStoreDigest(string(proposal.Input.Comparison.DefinitionCanonicalJSON)), proposal.Input.Comparison.DefinitionSHA256)
			other, err := f.sp.Collections().Create(f.ctx, space.CollectionCreateParams{Name: "not a member"})
			require.NoError(t, err)
			otherProp, err := f.sp.Collections().AddProperty(f.ctx, other, space.PropertyDraft{Name: "relation", Kind: space.PropertyKindArray, Items: &space.PropertyDraft{Kind: space.PropertyKindString}, XFormat: map[string]any{"type": "relation"}})
			require.NoError(t, err)
			badCapture := proposal.Request
			badCapture.OperationID = structuralStoreDigest("unowned-" + authority)
			badCapture.Operation.OwnerID = other
			badCapture.Operation.PropertyID = otherProp
			badCapture.Operation.Values = []string{"any://" + f.objectID}
			_, err = service.CaptureStructuralRelationValue(f.ctx, badCapture, server.ValidateStructuralRelationValue)
			require.Error(t, err, "known definition without actual owner membership must refuse")
			bad := proposal.Input
			bad.Comparison.ObjectRowSHA256 = structuralStoreDigest("forged row")
			_, err = service.PrepareStructuralRelationValue(f.ctx, bad, server.ValidateStructuralRelationValue)
			require.Error(t, err)
			_, err = service.StructuralRelationValueStatus(f.ctx, proposal.Input, server.ValidateStructuralRelationValue)
			require.EqualError(t, err, "migration intent: preparation not found")
			prepared, err := service.PrepareStructuralRelationValue(f.ctx, proposal.Input, server.ValidateStructuralRelationValue)
			require.NoError(t, err)
			require.False(t, prepared.Record.NativeRecordObserved)
			require.Equal(t, space.StructuralRelationValueContract, prepared.Record.Grammar)
			require.Equal(t, []string{f.objectID}, prepared.Record.NativeRecordIDs)
			require.Equal(t, before.Editor.NativeFrontier, torahStoreRead(t, f).Editor.NativeFrontier)
			f.close()
			f.open()
			service = relationStoreService(t, f)
			status, err := service.StructuralRelationValueStatus(f.ctx, proposal.Input, server.ValidateStructuralRelationValue)
			require.NoError(t, err)
			require.Equal(t, prepared.Record.ChangeID, status.Record.ChangeID)
			stored, err := service.CommitStructuralRelationValue(f.ctx, proposal.Input, server.ValidateStructuralRelationValue)
			require.NoError(t, err)
			require.True(t, stored.Record.NativeRecordObserved)
			require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
			require.Equal(t, prepared.Record.RawSHA256, stored.Record.RawSHA256)
			require.Equal(t, prepared.Record.PayloadSHA256, stored.Record.PayloadSHA256)
			after := torahStoreRead(t, f)
			require.Equal(t, before.Editor.Blocks, after.Editor.Blocks)
			require.Equal(t, before.Effects, after.Effects)
			rowAfter, err := f.sp.Properties().Get(f.ctx, f.objectID)
			require.NoError(t, err)
			require.Len(t, rowAfter.GetArray(owner, property), 2)
			require.Equal(t, values, []string{rowAfter.GetArray(owner, property)[0].GetString(), rowAfter.GetArray(owner, property)[1].GetString()})
			relationStoreOtherFields(t, rowBefore, rowAfter, owner, property, proposal.Input.Binding.AccountID)
			// [] is a separate explicit SET, not null/unset or a hidden graph edit.
			clear := relationStoreCapture(t, f, owner, property, "relation-clear-"+authority, []string{})
			require.True(t, clear.Input.Comparison.ValuePresent)
			require.Equal(t, rowAfter.Get(owner, property).MarshalTo(nil), clear.Input.Comparison.ValueCanonical)
			_, err = service.PrepareStructuralRelationValue(f.ctx, clear.Input, server.ValidateStructuralRelationValue)
			require.NoError(t, err)
			_, err = service.CommitStructuralRelationValue(f.ctx, clear.Input, server.ValidateStructuralRelationValue)
			require.NoError(t, err)
			cleared := torahStoreRead(t, f)
			clearRow, err := f.sp.Properties().Get(f.ctx, f.objectID)
			require.NoError(t, err)
			require.NotNil(t, clearRow.Get(owner, property))
			require.Empty(t, clearRow.GetArray(owner, property))
			relationStoreOtherFields(t, rowAfter, clearRow, owner, property, clear.Input.Binding.AccountID)
			// A later definition removal cannot turn a stored record into an
			// absent intent or cause reconstruction with a new value/version.
			err = f.sp.Collections().RemoveProperty(f.ctx, owner, property)
			require.NoError(t, err)
			f.close()
			f.open()
			service = relationStoreService(t, f)
			neverCalled := func(space.PropertyDef, []string) error {
				t.Error("stored relation replay called current definition validator")
				return errors.New("not current authority")
			}
			for _, call := range []func() (*space.StructuralRelationValueResult, error){func() (*space.StructuralRelationValueResult, error) {
				return service.StructuralRelationValueStatus(f.ctx, proposal.Input, neverCalled)
			}, func() (*space.StructuralRelationValueResult, error) {
				return service.PrepareStructuralRelationValue(f.ctx, proposal.Input, neverCalled)
			}, func() (*space.StructuralRelationValueResult, error) {
				return service.CommitStructuralRelationValue(f.ctx, proposal.Input, neverCalled)
			}} {
				result, e := call()
				require.NoError(t, e)
				require.Equal(t, stored.Record.ChangeID, result.Record.ChangeID)
				require.Equal(t, stored.Record.RawSHA256, result.Record.RawSHA256)
				require.Equal(t, stored.Record.PayloadSHA256, result.Record.PayloadSHA256)
			}
			collision := proposal.Input
			collision.Operation.Values = []string{}
			_, err = service.PrepareStructuralRelationValue(f.ctx, collision, server.ValidateStructuralRelationValue)
			require.Error(t, err)
			_, err = f.sp.Properties().Set(f.ctx, f.objectID, owner, map[string]any{opaque: "generic must refuse"})
			require.Error(t, err)
			require.Equal(t, cleared.Editor.NativeFrontier, torahStoreRead(t, f).Editor.NativeFrontier)
			frozen, err := json.Marshal(proposal.Input)
			require.NoError(t, err)
			require.True(t, bytes.Contains(frozen, []byte(`"ValueCanonical":null`)))
		})
	}
}
