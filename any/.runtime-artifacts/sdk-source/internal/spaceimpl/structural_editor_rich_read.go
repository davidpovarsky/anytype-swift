package spaceimpl

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorCompleteRichReadService = (*objectService)(nil)

func (o *objectService) ReadStructuralEditorRich(ctx context.Context, input space.StructuralEditorRichReadRequest) (*space.StructuralEditorRichRead, error) {
	if input.Contract != space.StructuralEditorCompleteRichReadContract || input.ObjectID == "" {
		return nil, space.ErrStructuralEditorProtocol
	}
	// Exactly one original read owns Store/account/ACL/epoch/frontier and
	// complete effect closure. Its returned Window is not reconstructed.
	window, err := o.ReadTorahQuoteInsertions(ctx, space.TorahQuoteInsertionReadRequest{
		Contract: space.TorahQuoteInsertionContract, ObjectID: input.ObjectID, EpochCID: input.EpochCID,
	})
	if err != nil {
		return nil, err
	}
	if window == nil || window.Editor == nil || !window.CompleteOperationClosureVerified ||
		window.Contract != space.TorahQuoteInsertionContract || window.Editor.ObjectID != input.ObjectID ||
		(input.EpochCID != "" && window.Editor.EpochCID != input.EpochCID) {
		return nil, space.ErrStructuralEditorUnavailable
	}
	out := &space.StructuralEditorRichRead{Contract: space.StructuralEditorCompleteRichReadContract,
		StyleContract: space.StructuralEditorRichStyleContract, Window: window,
		Styles: make([]space.StructuralEditorRichBlockStyle, 0, len(window.Editor.Blocks))}
	for _, block := range window.Editor.Blocks {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		style, supported, err := object.ProjectStructuralEditorRichStyle(block.ID, block.Type, block.ContentSHA256, block.CanonicalContent)
		if err != nil {
			return nil, err
		}
		out.Styles = append(out.Styles, space.StructuralEditorRichBlockStyle{BlockID: block.ID,
			Type: block.Type, ContentSHA256: block.ContentSHA256, Supported: supported, Style: style})
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	return out, nil
}
