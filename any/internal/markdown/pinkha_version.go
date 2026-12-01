package markdown

import (
	"context"
	"github.com/anyproto/any-sync-sdk/space"
)

// GetWithSequence returns the body version and exact write precondition from
// ONE tombstone-inclusive native query. Callers must also bind the server run.
func GetWithSequence(ctx context.Context, sp space.Space, objectID, collection string) (Document, uint64, error) {
	gen, err := sp.Changes().Generation(ctx)
	if err != nil {
		return Document{}, 0, err
	}
	doc, _, seq, err := readDocument(ctx, sp, objectID, collection, gen)
	return doc, seq, err
}
