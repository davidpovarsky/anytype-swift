package object

import (
	"context"
	"errors"
	"sort"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

var ErrReplayInProgress = errors.New("object: native replay has not finished")
var ErrReplayNativeOrder = errors.New("object: native replay order or cohort is inconsistent")

// Storage.GetAfterAddSeq returns native OrderId order; AddAll assigns one
// shared AddSeq. Replay acknowledges complete insertion cohorts in increasing
// AddSeq, retaining the exact native OrderId inside each cohort. Neither field
// is synthesized. Native headers still supply every semantic version/signature.
func orderNativeReplay(ctx context.Context, tree objecttree.ObjectTree, from uint64,
	batch []*replayItem) error {
	for _, item := range batch {
		if item == nil {
			return ErrReplayNativeOrder
		}
	}
	sort.SliceStable(batch, func(i, j int) bool {
		if batch[i].addSeq != batch[j].addSeq {
			return batch[i].addSeq < batch[j].addSeq
		}
		return batch[i].orderId < batch[j].orderId
	})
	positions := make(map[string]int, len(batch))
	orders := make(map[string]bool, len(batch))
	for i, item := range batch {
		if item == nil || item.changeId == "" || item.orderId == "" || item.addSeq <= from || orders[item.orderId] {
			return ErrReplayNativeOrder
		}
		if _, duplicate := positions[item.changeId]; duplicate {
			return ErrReplayNativeOrder
		}
		positions[item.changeId], orders[item.orderId] = i, true
	}
	for i, item := range batch {
		if err := ctx.Err(); err != nil {
			return err
		}
		for _, parent := range item.parents {
			if parent == tree.Id() {
				continue
			}
			if at, present := positions[parent]; present {
				if at >= i || batch[at].orderId >= item.orderId {
					return ErrReplayNativeOrder
				}
				continue
			}
			// Parents outside this pending cursor retain ORIGINAL native
			// admission/snapshot semantics. Ordinary encrypted snapshots may
			// have pruned ancestors; do not impose a new full-history rule.
			// Protected replay separately retains its strict complete-history
			// signature/ACL/prefix checks. No missing parent is fabricated.
		}
	}
	return nil
}

func (o *Object) applyNativeReplayCohorts(ctx context.Context, batch []*replayItem,
	complete bool, apply func(*replayItem), fatalErr *error) {
	for start := 0; start < len(batch) && *fatalErr == nil; {
		end := start + 1
		for end < len(batch) && batch[end].addSeq == batch[start].addSeq {
			end++
		}
		ids := make([]string, end-start)
		for i := start; i < end; i++ {
			ids[i-start] = batch[i].changeId
		}
		cohort, err := o.ctrl.BeginNativeReplayCohort(ctx, batch[start].addSeq, ids)
		if err != nil {
			*fatalErr = err
			return
		}
		func() {
			defer cohort.Abort()
			for i := start; i < end; i++ {
				item := batch[i]
				batch[i] = nil
				if err := ctx.Err(); err != nil {
					*fatalErr = err
					return
				}
				apply(item)
				if *fatalErr != nil {
					return
				}
				if err := cohort.Applied(item.changeId); err != nil {
					*fatalErr = err
					return
				}
			}
			if complete {
				// Every member has completed. Like the original AfterApply/
				// AfterReplay committed-work path, a last-member callback's
				// cancellation cannot turn durable completion into a false gap.
				// Cancellation before any remaining member still halts above.
				if err := cohort.Commit(context.WithoutCancel(ctx)); err != nil {
					*fatalErr = err
				}
			}
		}()
		start = end
	}
}
