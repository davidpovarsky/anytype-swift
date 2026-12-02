package objecttree

import (
	"context"
	"errors"
	"sync/atomic"
	"testing"

	anystore "github.com/anyproto/any-store"
	"github.com/stretchr/testify/require"
)

// This is a real original storage/iterator failure control, not a signature or
// ACL fixture. The wrapper retains the original query, sort, rows and close;
// only the documented iterator error boundary is injected.
func TestGetAfterAddSeqRequiresSuccessfulIteratorCompletion(t *testing.T) {
	for _, test := range []struct {
		name       string
		stepError  bool
		closeError bool
		stop       bool
		callback   bool
		wantRows   int
	}{
		{name: "step-error-before-remaining-row", stepError: true, wantRows: 1},
		{name: "close-error-after-complete-iteration", closeError: true, wantRows: 2},
		{name: "callback-error-keeps-precedence-over-close", closeError: true, stop: true, callback: true, wantRows: 1},
		{name: "successful-early-stop-keeps-original-behavior", stop: true, wantRows: 1},
	} {
		t.Run(test.name, func(t *testing.T) {
			ctx := context.Background()
			const treeID = "iterator-completion"
			original, _ := createTestStorage(t, treeID)
			storage := original.(*storage)
			var sequence atomic.Uint64
			storage.SetAddSeq(&sequence)
			require.NoError(t, storage.AddAll(ctx, []StorageChange{
				{Id: "first", OrderId: "b", RawChange: []byte("original-first"), SnapshotId: treeID, SnapshotCounter: 1},
				{Id: "second", OrderId: "c", RawChange: []byte("original-second"), SnapshotId: treeID, SnapshotCounter: 1},
			}, []string{"first", "second"}, treeID))

			stepFailure := errors.New("owned iterator step failure")
			closeFailure := errors.New("owned iterator close failure")
			callbackFailure := errors.New("owned original callback failure")
			var observed *nativeReplayCursorIterator
			collection := storage.changesColl
			storage.changesColl = &nativeReplayCursorCollection{
				Collection: collection,
				wrap: func(iterator anystore.Iterator) anystore.Iterator {
					observed = &nativeReplayCursorIterator{Iterator: iterator, failAfter: 1}
					if test.stepError {
						observed.stepError = stepFailure
					}
					if test.closeError {
						observed.closeError = closeFailure
					}
					return observed
				},
			}
			defer func() { storage.changesColl = collection }()
			var ids []string
			err := storage.GetAfterAddSeq(ctx, 0, func(_ context.Context, change StorageChange) (bool, error) {
				ids = append(ids, change.Id)
				require.Equal(t, uint64(1), change.AddSeq)
				if test.callback {
					return false, callbackFailure
				}
				return !test.stop, nil
			})
			require.Len(t, ids, test.wantRows)
			require.Equal(t, "first", ids[0])
			require.NotNil(t, observed)
			require.Equal(t, 1, observed.closeCalls)
			switch {
			case test.callback:
				// Preserve the exact existing callback error, not a replacement
				// or a successful EOF inferred from Next returning false.
				require.Equal(t, callbackFailure, err)
			case test.stepError:
				require.ErrorIs(t, err, stepFailure)
				require.True(t, observed.failedStep)
			case test.closeError:
				require.ErrorIs(t, err, closeFailure)
			default:
				require.NoError(t, err)
			}
		})
	}
}

type nativeReplayCursorCollection struct {
	anystore.Collection
	wrap func(anystore.Iterator) anystore.Iterator
}

func (c *nativeReplayCursorCollection) Find(filter any) anystore.Query {
	return &nativeReplayCursorQuery{Query: c.Collection.Find(filter), wrap: c.wrap}
}

type nativeReplayCursorQuery struct {
	anystore.Query
	wrap func(anystore.Iterator) anystore.Iterator
}

func (q *nativeReplayCursorQuery) Sort(fields ...any) anystore.Query {
	q.Query = q.Query.Sort(fields...)
	return q
}

func (q *nativeReplayCursorQuery) Iter(ctx context.Context) (anystore.Iterator, error) {
	iterator, err := q.Query.Iter(ctx)
	if err != nil {
		return nil, err
	}
	return q.wrap(iterator), nil
}

type nativeReplayCursorIterator struct {
	anystore.Iterator
	failAfter  int
	delivered  int
	stepError  error
	closeError error
	failedStep bool
	closeCalls int
}

func (i *nativeReplayCursorIterator) Next() bool {
	if i.stepError != nil && i.delivered == i.failAfter {
		i.failedStep = true
		return false
	}
	if !i.Iterator.Next() {
		return false
	}
	i.delivered++
	return true
}

func (i *nativeReplayCursorIterator) Err() error {
	if i.failedStep {
		return errors.Join(i.Iterator.Err(), i.stepError)
	}
	return i.Iterator.Err()
}

func (i *nativeReplayCursorIterator) Close() error {
	i.closeCalls++
	return errors.Join(i.Iterator.Close(), i.closeError)
}
