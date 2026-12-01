package object

import (
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/stretchr/testify/require"
)

// The actual original native capture is the oracle for the current window.
// No estimated or duplicated byte formula decides whether the current graph
// is readable. Seed/epoch DATA is canonically signed by the original fixture;
// this negative gate does not claim whole editor-fold acceptance.
func TestManagedStructuralControlFutureHistoryBoundsBeforeAppend(t *testing.T) {
	for _, kind := range []string{"seed", "epoch"} {
		t.Run(kind, func(t *testing.T) {
			f, pair := sourceStructuralFixture(t)
			ctx := context.Background()
			original := f.object.tree
			bound, err := commitguard.ManagedSourceBoundBuilder(nil, f.owner.GetPublic().Account(),
				"synthetic-native-network", f.object.spaceId)(original.Storage(), original.AclList())
			require.NoError(t, err)
			t.Cleanup(func() { require.NoError(t, bound.Close()) })
			f.object.tree = bound
			seed, manifest := sourceStructuralSeed(t, f, []string{pair[1].Id},
				[]string{f.object.Id(), pair[0].Id, pair[1].Id}, nil)
			var candidate *treechangeproto.RawTreeChangeWithId = seed
			if kind == "epoch" {
				f.ingest(t, seed)
				candidate = sourceStructuralEpoch(t, f, seed.Id, manifest.SeedSHA256, []string{seed.Id}, nil)
			}
			limits := DefaultStructuralHistoryLimits()
			_, err = f.object.CaptureStructuralHistory(ctx, f.object.Id(), limits)
			require.NoError(t, err)
			lo, hi := 1, limits.TotalBytes
			for lo < hi {
				mid := lo + (hi-lo)/2
				probe := limits
				probe.TotalBytes = mid
				_, err = f.object.CaptureStructuralHistory(ctx, f.object.Id(), probe)
				if err == nil {
					hi = mid
				} else {
					require.ErrorIs(t, err, ErrStructuralHistoryBound)
					lo = mid + 1
				}
			}
			limits.TotalBytes = lo
			_, err = f.object.CaptureStructuralHistory(ctx, f.object.Id(), limits)
			require.NoError(t, err, "the actual current native graph fits this complete capture")
			before := append([]string(nil), bound.Heads()...)
			bound.Lock()
			err = f.object.structuralManagedControlFutureFits(ctx, bound, candidate, limits)
			bound.Unlock()
			require.ErrorIs(t, err, ErrStructuralHistoryBound,
				"a new signed control cannot make the next complete capture unreadable")
			has, err := bound.Storage().Has(ctx, candidate.Id)
			require.NoError(t, err)
			require.False(t, has)
			require.Equal(t, before, bound.Heads())
			_, err = f.object.CaptureStructuralHistory(ctx, f.object.Id(), limits)
			require.NoError(t, err, "refusal leaves original current readback intact")
		})
	}
}
