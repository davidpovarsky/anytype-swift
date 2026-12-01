package editor

import (
	"context"
	"fmt"

	"github.com/anyproto/any-sync-sdk/space"
)

// PrepareMigration uses the same pure batch builder as Create. It deliberately
// requires an explicit position so a retry cannot choose a different sibling
// ordering. Native SDK code reserves/signs the operation and assigns its ID.
func PrepareMigration(ctx context.Context, sp space.Space, binding space.MigrationInput, objectID, collection string, in CreateInput) (space.MigrationReceipt, error) {
	if objectID == "" || collection != "editor_blocks" || in.Type == "" || in.Pos == "" {
		return space.MigrationReceipt{}, fmt.Errorf("blocks: prepared migration requires object, editor_blocks, type and position")
	}
	native, ok := sp.Objects().(space.PreparedMigrationService)
	if !ok {
		return space.MigrationReceipt{}, space.ErrCurrentWriterUnavailable
	}
	return native.PrepareMigrationBlock(ctx, binding, createBatch(objectID, collection, in))
}
