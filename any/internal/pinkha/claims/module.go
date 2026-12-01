package claims

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"slices"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
)

const (
	ModuleName  = "pinkha_torah_native"
	Dataset     = "pinkha_torah_claims_v1"
	DataVersion = "pinkha-torah-native-claims-v1"
	BundleID    = "pinkha/torah-native/v1"
	ContractID  = "pinkha-torah-native-v1"
)

// The canonical carrier is a derived bundle root. Its immutable native root
// seed, not a mutable name/registry winner, binds the operation domain.
func RootSeed() []byte { return []byte("builtin:bundleRoot:" + BundleID) }

func NewModule() handler.Module {
	return handler.Module{Name: ModuleName, Canonical: Dataset, CanonicalOnly: true,
		Reserved: true, NoCopy: true, DataVersion: DataVersion, HandlerVersion: 1,
		New: func(handler.ModuleInstance) handler.Dataset {
			return handler.Dataset{Handler: NativeHandler{}, Schema: DatasetSchema(),
				Indexes: []anystore.IndexInfo{
					{Name: "pinkha_operation", Fields: []string{"logicalKey"}},
					{Name: "pinkha_target", Fields: []string{"targetObjectId", "targetBlockId"}},
					{Name: "pinkha_sources", Fields: []string{SourcesIndexKey}},
					{Name: "pinkha_topics", Fields: []string{TopicsIndexKey}},
					{Name: "pinkha_words", Fields: []string{WordsIndexKey}},
					{Name: "pinkha_semantic_status", Fields: []string{SemanticStatusKey}},
					{Name: "pinkha_related_source", Fields: []string{RelatedIndexKey}},
				}, DisableFilteredReplay: true}
		}}
}

func DatasetSchema() handler.Schema {
	str := func() *handler.FieldShape { return handler.Leaf(handler.PropertyKindString) }
	fields := []handler.Field{{Id: "version", Schema: handler.Leaf(handler.PropertyKindNumber), Scope: handler.ScopeSynced, Required: true}}
	for _, key := range []string{"operationId", "spaceId", "authorId", "kind", "targetObjectId", "targetBlockId", "providerId", "canonicalRef", "payload", "logicalKey", "contentHash"} {
		fields = append(fields, handler.Field{Id: key, Schema: str(), Scope: handler.ScopeSynced, Required: true})
	}
	observedShape := handler.Leaf(handler.PropertyKindArray)
	observedShape.Items = str()
	fields = append(fields, handler.Field{Id: "observed", Schema: observedShape, Scope: handler.ScopeSynced, Required: true})
	for _, key := range []string{"creator", "nativeChangeId", "nativeACLHeadId"} {
		fields = append(fields, handler.Field{Id: key, Schema: str(), Scope: handler.ScopeDerived})
	}
	fields = append(fields, handler.Field{Id: SemanticStatusKey, Schema: str(), Scope: handler.ScopeDerived})
	fields = append(fields, handler.Field{Id: RelatedIndexKey, Schema: str(), Scope: handler.ScopeDerived})
	for _, key := range []string{SourcesIndexKey, TopicsIndexKey, WordsIndexKey} {
		shape := handler.Leaf(handler.PropertyKindArray)
		shape.Items = str()
		fields = append(fields, handler.Field{Id: key, Schema: shape, Scope: handler.ScopeDerived})
	}
	return handler.Schema{Fields: fields, IdRule: handler.IdUser, IdPattern: "^[a-f0-9]{128}$", IdMaxLen: 128, DeleteBy: handler.DeleteByNone}
}

type NativeHandler struct{ handler.DefaultHandler }

var _ handler.GuardedHandler = NativeHandler{}

func (NativeHandler) GuardRootSeed() []byte { return RootSeed() }

var ErrOrderedOperationCollision = errors.New("native ordered operation collision")

func reject(reason string) error { return fmt.Errorf("%w: pinkha %s", handler.ErrValidation, reason) }

func recordClaim(rec *handler.RecordChange) (Claim, error) {
	if rec == nil || !rec.Upsert || len(rec.Ops) != 1 {
		return Claim{}, reject("immutable create required")
	}
	op := rec.Ops[0]
	if op.Type != handler.OpSet || len(op.Path) != 0 || op.Payload == nil || op.Payload.Type() != anyenc.TypeObject {
		return Claim{}, reject("one complete record set required")
	}
	for _, key := range []string{"version", "operationId", "spaceId", "authorId", "kind", "targetObjectId", "targetBlockId", "providerId", "canonicalRef", "payload", "observed", "logicalKey", "contentHash"} {
		value := op.Payload.Get(key)
		if value == nil {
			return Claim{}, reject("incomplete immutable record")
		}
		expected := anyenc.TypeString
		if key == "version" {
			expected = anyenc.TypeNumber
		}
		if key == "observed" {
			expected = anyenc.TypeArray
		}
		if value.Type() != expected {
			return Claim{}, reject("invalid immutable field type")
		}
	}
	raw := []byte(op.Payload.String())
	c, err := DecodeRecord(rec.Id, raw)
	if err != nil {
		return Claim{}, errors.Join(handler.ErrValidation, err)
	}
	return c, nil
}

func validateEnvelope(ch *handler.Change, requireSigned bool) ([]Claim, error) {
	if ch == nil || ch.Dataset != Dataset || ch.DataVersion != DataVersion ||
		!ch.ObjectDerived || !bytes.Equal(ch.ObjectRootPayload, RootSeed()) ||
		ch.SpaceId == "" || ch.Creator == "" || len(ch.Records) == 0 || len(ch.Records) > 256 {
		return nil, reject("native carrier or protocol mismatch")
	}
	if requireSigned && (ch.ChangeId == "" || ch.ACLHeadId == "") {
		return nil, reject("signed provenance missing")
	}
	claims := make([]Claim, 0, len(ch.Records))
	seen := make(map[string]bool)
	for i := range ch.Records {
		c, err := recordClaim(&ch.Records[i])
		if err != nil {
			return nil, err
		}
		if c.Operation.SpaceID != ch.SpaceId || c.Operation.AuthorID != ch.Creator {
			return nil, reject("native Space or author mismatch")
		}
		if seen[c.ID] {
			return nil, reject("duplicate record in batch")
		}
		seen[c.ID] = true
		claims = append(claims, c)
	}
	return claims, nil
}

// ValidateNative is called by the AnySync tree content validator before storage
// and by the apply handler. It deliberately does not read mutable replica state.
func (NativeHandler) ValidateNative(ch *handler.Change) error {
	_, err := validateEnvelope(ch, true)
	return err
}

func (NativeHandler) LocalTargets(ch *handler.Change) ([]string, error) {
	if ch == nil || len(ch.Records) == 0 || len(ch.Records) > 256 {
		return nil, reject("batch bound")
	}
	ids := []string{}
	for i := range ch.Records {
		c, err := recordClaim(&ch.Records[i])
		if err != nil {
			return nil, err
		}
		ids = append(ids, c.Operation.Target.ObjectID)
	}
	slices.Sort(ids)
	return slices.Compact(ids), nil
}

func (NativeHandler) ValidateLocal(ch *handler.Change, view handler.LocalReadView) error {
	claims, err := validateEnvelope(ch, false)
	if err != nil {
		return err
	}
	if view == nil {
		return reject("native target fence unavailable")
	}
	batchKeys := map[string]string{}
	present := 0
	for _, c := range claims {
		key := operationKey(c.Operation.SpaceID, c.Operation.OperationID)
		if previous, ok := batchKeys[key]; ok && previous != c.ID {
			return errors.Join(handler.ErrValidation, ErrOrderedOperationCollision)
		}
		batchKeys[key] = c.ID
		variants, err := view.Query(ch.ObjectId, Dataset, map[string]any{"logicalKey": key}, MaxVariants+1)
		if err != nil {
			return err
		}
		if len(variants) > MaxVariants {
			return ErrReadLimit
		}
		if len(variants) == 1 {
			present++
		}
		for _, v := range variants {
			old, err := ClaimFromStored(v)
			if err != nil {
				return err
			}
			if old.ID != c.ID {
				return errors.Join(handler.ErrValidation, ErrOrderedOperationCollision)
			}
		}
		for _, id := range c.Operation.Observed {
			stored, err := view.Lookup(ch.ObjectId, Dataset, id[:64]+id[65:])
			if err != nil {
				return err
			}
			if stored == nil {
				return reject("unobserved predecessor")
			}
			old, err := ClaimFromStored(stored)
			if err != nil {
				return err
			}
			if old.Operation.SpaceID != c.Operation.SpaceID || old.Operation.Target != c.Operation.Target {
				return reject("predecessor target mismatch")
			}
		}
		if err := validateTarget(ch.SpaceId, c.Operation.Target, view); err != nil {
			return err
		}
	}
	if present > 0 && present != len(claims) {
		return reject("mixed retry and new batch; submit separately")
	}
	ch.NativeAlreadyApplied = present == len(claims)
	return nil
}

func (NativeHandler) BeforeCreate(ctx *handler.ChangeCtx, rec *handler.RecordChange, sink *handler.Sink) error {
	if ctx == nil || ctx.Change == nil || sink == nil {
		return reject("missing native context")
	}
	if _, err := validateEnvelope(ctx.Change, true); err != nil {
		return err
	}
	c, err := recordClaim(rec)
	if err != nil {
		return err
	}
	a := &anyenc.Arena{}
	for key, value := range map[string]string{"creator": ctx.Change.Creator, "nativeChangeId": ctx.Change.ChangeId, "nativeACLHeadId": ctx.Change.ACLHeadId} {
		sink.Derive(handler.Op{Type: handler.OpSet, Path: []string{key}, Payload: a.NewString(value)})
	}
	status, projection := SemanticIndex(c)
	sink.Derive(handler.Op{Type: handler.OpSet, Path: []string{SemanticStatusKey}, Payload: a.NewString(status)})
	related := ""
	if c.Operation.Kind != Remove {
		if b, err := bind(c); err == nil {
			related = b.RelatedIdentity
		}
	}
	sink.Derive(handler.Op{Type: handler.OpSet, Path: []string{RelatedIndexKey}, Payload: a.NewString(related)})
	for key, values := range map[string][]string{SourcesIndexKey: projection.Sources, TopicsIndexKey: projection.Topics, WordsIndexKey: projection.Words} {
		raw, err := json.Marshal(values)
		if err != nil {
			return err
		}
		value, err := anyenc.ParseJson(string(raw))
		if err != nil {
			return err
		}
		sink.Derive(handler.Op{Type: handler.OpSet, Path: []string{key}, Payload: value})
	}
	return nil
}

func (NativeHandler) BeforeModify(ctx *handler.ChangeCtx, rec *handler.RecordChange, op *handler.Op, sink *handler.Sink) error {
	// The controller invokes BeforeModify for the payload's fields after its
	// successful BeforeCreate. Only that creating change may set them.
	if ctx == nil || ctx.Change == nil || ctx.Before == nil ||
		ctx.Before.GetString("_ver", "id") != string(ctx.Change.VersionId) {
		return reject("immutable claim")
	}
	_, err := recordClaim(rec)
	return err
}

func (NativeHandler) BeforeDelete(*handler.ChangeCtx, *handler.RecordChange, *handler.Sink) error {
	return reject("append an observed remove")
}

func ClaimFromStored(v *anyenc.Value) (Claim, error) {
	if v == nil || v.Get("_deletedAt") != nil {
		return Claim{}, reject("missing immutable record")
	}
	obj, err := v.Object()
	if err != nil {
		return Claim{}, err
	}
	fields := make(map[string]json.RawMessage)
	obj.Visit(func(key []byte, value *anyenc.Value) {
		switch string(key) {
		case "version", "operationId", "spaceId", "authorId", "kind", "targetObjectId", "targetBlockId", "providerId", "canonicalRef", "payload", "observed", "logicalKey", "contentHash":
			fields[string(key)] = []byte(value.String())
		}
	})
	raw, err := json.Marshal(fields)
	if err != nil {
		return Claim{}, err
	}
	if len(fields) != 13 {
		return Claim{}, reject("incomplete stored immutable record")
	}
	c, err := DecodeRecord(v.GetString("id"), raw)
	if err != nil {
		return Claim{}, err
	}
	if v.GetString("creator") != c.Operation.AuthorID || v.GetString("nativeChangeId") == "" || v.GetString("nativeACLHeadId") == "" {
		return Claim{}, reject("stored native provenance mismatch")
	}
	return c, nil
}

func validateTarget(spaceID string, target Target, view handler.LocalReadView) error {
	row, err := view.Lookup(target.ObjectID, "objects", target.ObjectID)
	if err != nil {
		return err
	}
	if err := validateTargetRow(spaceID, target, row); err != nil {
		return err
	}
	if err := validateDocumentType(view, row.GetString("any", "type")); err != nil {
		return err
	}
	return validateBlockPath(target, view)
}

func validateTargetRow(spaceID string, target Target, row *anyenc.Value) error {
	if row == nil || row.Get("_deletedAt") != nil || row.GetString("id") != target.ObjectID || row.GetString("spaceId") != spaceID {
		return reject("native target missing or foreign")
	}
	if row.GetString("any", "type") == "" {
		return reject("untyped document")
	}
	if collections := row.Get("any", "collections"); collections != nil {
		if collections.Type() != anyenc.TypeArray {
			return reject("invalid target membership")
		}
		for _, value := range collections.GetArray() {
			if value.Type() != anyenc.TypeString {
				return reject("invalid target membership")
			}
			if value.GetString() == "bin" || value.GetString() == "template" {
				return reject("ineligible document")
			}
		}
	}
	return nil
}

func validateBlockPath(target Target, view handler.LocalReadView) error {
	seen := map[string]bool{}
	for id := target.BlockID; id != ""; {
		if seen[id] || len(seen) >= 256 {
			return reject("cyclic or unbounded block path")
		}
		seen[id] = true
		block, err := view.Lookup(target.ObjectID, "editor_blocks", id)
		if err != nil {
			return err
		}
		if block == nil || block.Get("_deletedAt") != nil || block.GetString("id") != id {
			return reject("orphaned block")
		}
		parent := block.Get("nav", "parentId")
		if parent == nil || parent.Type() != anyenc.TypeString {
			return reject("invalid block parent")
		}
		id = parent.GetString()
	}
	return nil
}

func validateDocumentType(view handler.LocalReadView, typeID string) error {
	// Built-in Page is a compiled immutable descriptor. Custom types must be
	// checked against their current locked native definition, never names.
	if typeID == "page" {
		return nil
	}
	definitions, ok := view.(handler.NativeTypeDefinitionView)
	if !ok {
		return reject("native document type policy unavailable")
	}
	eligible, err := definitions.TypeDeclaresDataset(typeID, "editor", "editor_blocks", true)
	if err != nil {
		return err
	}
	if !eligible {
		return reject("type lacks the canonical editor module")
	}
	return nil
}
