package smartblock

import (
	"testing"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/stretchr/testify/require"
)

func TestManagedTableApplyConsumedOnFirstRefusal(t *testing.T) {
	owner, foreign := &smartBlock{}, &smartBlock{}
	candidate := state.NewDoc("object", nil).(*state.State)
	pending := &managedTableApply{owner: owner, candidate: candidate}
	_, err := pending.consume(foreign, candidate)
	require.ErrorIs(t, err, errManagedTableApply)
	require.True(t, pending.consumed)
	// Returning to the original pointer cannot revive the handoff after the
	// first owner failure. No hooks, Apply, State stamp, or source push is used.
	_, err = pending.consume(owner, candidate)
	require.ErrorIs(t, err, errManagedTableApply)
	require.Nil(t, pending.intent)
	require.Nil(t, owner.source)
}
