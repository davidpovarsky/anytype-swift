package object

import (
	"context"
	"fmt"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/stretchr/testify/require"
)

// This boundary test exercises the candidate callback used by the original
// AddContentWithValidator before its prepared-checkpoint callback. The peer
// acceptance separately supplies an actual signed4MiB append and proves that
// a refused candidate leaves native storage heads and all prior files intact.
func TestManagedSourceCapacityNeverCheckpointsAnUnreadableCandidate(t *testing.T) {
	for _, mode := range []string{"last readable node", "node overflow", "last readable byte", "byte overflow", "stale frontier", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			snapshot := ManagedSourceSnapshot{Heads: []string{"captured-native-head"}, ProofBytes: 100, seen: map[string]bool{"root": true}}
			candidate := objecttree.StorageChange{Id: "candidate-from-native-signer", PrevIds: []string{"captured-native-head"}, RawChange: make([]byte, 256)}
			charge := 100
			nodeCount := 1
			switch mode {
			case "last readable node":
				nodeCount = managedSourceProofNodes - 1
			case "node overflow":
				nodeCount = managedSourceProofNodes
			case "last readable byte", "byte overflow":
				snapshot.ProofBytes = managedSourceProofLimit - len(candidate.RawChange) - charge
				if mode == "byte overflow" {
					snapshot.ProofBytes++
				}
			case "stale frontier":
				candidate.PrevIds = []string{"different-native-head"}
			case "cancelled":
				cancel()
			}
			for i := 1; i < nodeCount; i++ {
				snapshot.seen[fmt.Sprintf("existing-native-node-%d", i)] = true
			}
			checkpoints := 0
			callback := managedSourceAppendCapacity(ctx, snapshot, charge, func(got objecttree.StorageChange) error {
				checkpoints++
				require.Equal(t, candidate, got)
				return nil
			})
			err := callback(candidate)
			switch mode {
			case "last readable node", "last readable byte":
				require.NoError(t, err)
				require.Equal(t, 1, checkpoints)
			case "stale frontier":
				require.ErrorIs(t, err, managedsource.ErrObsolete)
				require.Zero(t, checkpoints)
			case "cancelled":
				require.ErrorIs(t, err, context.Canceled)
				require.Zero(t, checkpoints)
			default:
				require.ErrorIs(t, err, managedsource.ErrCapacity)
				require.Zero(t, checkpoints, "refusal must happen before the durable prepared checkpoint and native AddAll")
			}
		})
	}
}
