package crdt

import "context"

// Closed trigger selection only. Both entry points use the ORIGINAL complete
// projection/meta transaction. This DATA boundary grants no native authority;
// Object must first authenticate the signed envelope and full compound fold.
type editorLifecycleReplayGrammar uint8

const (
	originalEditorLifecycleReplay editorLifecycleReplayGrammar = iota
	torahQuoteLifecycleReplay
)

func (grammar editorLifecycleReplayGrammar) matches(ch Change) bool {
	switch grammar {
	case originalEditorLifecycleReplay:
		return (ch.Dataset == "editor_blocks" && ch.DataVersion == "pinkha-structural-editor-v2") ||
			(ch.Dataset == "pinkha_structural_editor_epoch" && ch.DataVersion == "pinkha-structural-editor-epoch-v2")
	case torahQuoteLifecycleReplay:
		return ch.Dataset == "editor_blocks" && ch.DataVersion == "pinkha-torah-quote-insertion-v1"
	default:
		return false
	}
}

// CommitTorahQuoteProjectionReplay admits only the new signed carrier's
// replay header after Object has joined its exact native history and semantic
// effect. It adds no collection, hash, index, writer lease or second commit.
func (c *Controller) CommitTorahQuoteProjectionReplay(ctx context.Context,
	position StructuralProjectionPosition, ch Change, expectedSHA256 string,
	batch StructuralProjectionBatch) (*StructuralProjectionSnapshot, error) {
	return c.commitEditorLifecycleProjectionReplay(ctx, position, ch, expectedSHA256, batch, torahQuoteLifecycleReplay)
}
