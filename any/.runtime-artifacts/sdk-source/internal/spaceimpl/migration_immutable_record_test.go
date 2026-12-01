package spaceimpl

import (
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/schema"
)

func TestImmutableRecordDeclarationRejectsWritableOrUnownedShapes(t *testing.T) {
	base := func() schema.Dataset {
		return schema.Dataset{DeleteBy: schema.DeleteByNone, Fields: []schema.Field{
			{Id: "source", Schema: schema.Leaf(schema.KindString), Required: true},
			{Id: "importedBy", Schema: schema.Leaf(schema.KindString), Stamp: schema.StampCreator},
			{Id: "importedAt", Schema: schema.Leaf(schema.KindDatetime), Stamp: schema.StampCreateTime},
		}}
	}
	if !immutableRecordDeclaration(base()) {
		t.Fatal("original native write-once/no-delete declaration refused")
	}
	for _, mode := range []string{"dynamic", "delete", "caller-id", "late-field", "mutable", "unstamped-derived", "local", "modify-stamp", "required-stamp", "duplicate", "path", "untyped"} {
		t.Run(mode, func(t *testing.T) {
			d := base()
			switch mode {
			case "dynamic":
				d.Dynamic = true
			case "delete":
				d.DeleteBy = schema.DeleteByAnyone
			case "caller-id":
				d.IdRule = schema.IdUser
			case "late-field":
				d.Fields[0].Additive = true
			case "mutable":
				d.Fields[0].MutableBy = schema.MutableByAnyone
			case "unstamped-derived":
				d.Fields[0].Scope = schema.ScopeDerived
			case "local":
				d.Fields[0].Scope = schema.ScopeLocal
			case "modify-stamp":
				d.Fields[2].Stamp = schema.StampModifyTime
			case "required-stamp":
				d.Fields[1].Required = true
			case "duplicate":
				d.Fields[1].Id = "source"
			case "path":
				d.Fields[0].Id = "source.value"
			case "untyped":
				d.Fields[0].Schema = nil
			}
			if immutableRecordDeclaration(d) {
				t.Fatal("non-immutable shape admitted")
			}
		})
	}
}

func TestImmutableRecordValuesRejectNativeStampAndMissingRequiredInput(t *testing.T) {
	d := schema.Dataset{Fields: []schema.Field{
		{Id: "source", Schema: schema.Leaf(schema.KindString), Scope: schema.ScopeSynced, Required: true},
		{Id: "importedBy", Schema: schema.Leaf(schema.KindString), Scope: schema.ScopeDerived, Stamp: schema.StampCreator},
	}}.Normalized()
	if !immutableRecordValues(d, map[string]any{"source": "original"}) {
		t.Fatal("source value refused")
	}
	for _, values := range []map[string]any{
		{}, {"source": "original", "importedBy": "forged"}, {"source": "original", "unknown": true},
	} {
		if immutableRecordValues(d, values) {
			t.Fatal("unowned or incomplete input admitted")
		}
	}
}
