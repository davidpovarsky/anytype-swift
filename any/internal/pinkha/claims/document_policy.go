package claims

import (
	"context"
	"slices"

	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

const DocumentPolicy = "canonical-editor-module-v1"

type DocumentTypeProof struct {
	Contract               string    `json:"contract"`
	Version                int       `json:"version"`
	Policy                 string    `json:"policy"`
	SpaceID                string    `json:"spaceId"`
	TypeID                 string    `json:"typeId"`
	Eligible               bool      `json:"eligible"`
	CanonicalEditorDataset string    `json:"canonicalEditorDataset"`
	Readiness              Readiness `json:"readiness"`
}

type DocumentTargetProof struct {
	DocumentTypeProof
	ObjectID    string   `json:"objectId"`
	Collections []string `json:"collections"`
	CanWrite    bool     `json:"canWrite"`
}

func ReadDocumentType(ctx context.Context, sp space.Space, typeID string) (DocumentTypeProof, error) {
	if !validText(typeID, true, 1024) {
		return DocumentTypeProof{}, ErrInvalid
	}
	info, err := sp.Types().Get(ctx, typeID)
	if err != nil {
		return DocumentTypeProof{}, err
	}
	ids := []string{}
	if !info.BuiltIn {
		ids = append(ids, typeID)
	}
	out := DocumentTypeProof{Contract: ContractID, Version: 1, Policy: DocumentPolicy, SpaceID: sp.Id(), TypeID: typeID, CanonicalEditorDataset: "editor_blocks"}
	err = space.NativeReadSnapshot(ctx, sp, ids, func(view handler.NativeReadView) error {
		definitions, ok := view.(handler.NativeTypeDefinitionView)
		if !ok {
			return reject("native document policy unavailable")
		}
		eligible, err := definitions.TypeDeclaresDataset(typeID, "editor", "editor_blocks", true)
		if err != nil {
			return err
		}
		out.Eligible = eligible
		out.Readiness = readiness(view, "complete", map[string]any{"policy": DocumentPolicy, "typeId": typeID, "eligible": eligible})
		return nil
	})
	return out, err
}

func ReadDocumentTarget(ctx context.Context, sp space.Space, objectID string) (DocumentTargetProof, error) {
	if !validText(objectID, true, 1024) {
		return DocumentTargetProof{}, ErrInvalid
	}
	out := DocumentTargetProof{DocumentTypeProof: DocumentTypeProof{Contract: ContractID, Version: 1, Policy: DocumentPolicy, SpaceID: sp.Id(), Eligible: true, CanonicalEditorDataset: "editor_blocks"}, ObjectID: objectID, Collections: []string{}}
	err := space.NativeReadSnapshot(ctx, sp, []string{objectID}, func(view handler.NativeReadView) error {
		row, err := nativeTargetRow(view, sp.Id(), Target{ObjectID: objectID})
		if err != nil {
			return err
		}
		out.TypeID = row.GetString("any", "type")
		out.CanWrite = view.CanWrite()
		for _, value := range row.GetArray("any", "collections") {
			out.Collections = append(out.Collections, value.GetString())
		}
		slices.Sort(out.Collections)
		out.Collections = slices.Compact(out.Collections)
		out.Readiness = readiness(view, "complete", map[string]any{"policy": DocumentPolicy, "row": row.String()})
		return nil
	})
	return out, err
}
