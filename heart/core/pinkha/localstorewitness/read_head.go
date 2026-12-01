//go:build pinkha_loaded_account_witness

package localstorewitness

// NativeACLReadHead is an immutable join from an already captured native read
// transaction. Its identifiers are private data, not a public audit receipt.
type NativeACLReadHead struct {
	spaceID string
	aclID   string
	headID  string
}

func (h NativeACLReadHead) SpaceID() string { return h.spaceID }
func (h NativeACLReadHead) ACLID() string   { return h.aclID }
func (h NativeACLReadHead) HeadID() string  { return h.headID }

// NativeACLHead performs no live query or semantic replay. It preserves the
// original Witness and its fixture-only Capture/census contracts unchanged.
func (w *Witness) NativeACLHead() (NativeACLReadHead, error) {
	if w == nil || !w.complete || w.binding.Authority != NativeOwnedStoreAuthority {
		return NativeACLReadHead{}, ErrOwnership
	}
	state, err := w.collection("state").stringID(w.binding.SpaceID)
	if err != nil {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	aclID, err := requiredString(state, "a")
	if err != nil {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	entry, err := w.collection("heads").stringID(aclID)
	if err != nil {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	headValue, err := uniqueField(entry, "h")
	if err != nil {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	heads, err := headValue.Array()
	if err != nil || len(heads) != 1 {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	raw, err := heads[0].StringBytes()
	if err != nil || len(raw) == 0 {
		return NativeACLReadHead{}, ErrIncompleteBinding
	}
	// The pinned head-storage schema treats an absent d as NotDeleted. If it
	// is present, require a unique typed exact zero, never truncating a number.
	if entry.Get("d") != nil {
		deleted, fieldErr := uniqueField(entry, "d")
		if fieldErr != nil {
			return NativeACLReadHead{}, ErrIncompleteBinding
		}
		n, numberErr := deleted.Float64()
		if numberErr != nil || n != 0 {
			return NativeACLReadHead{}, ErrIncompleteBinding
		}
	}
	return NativeACLReadHead{spaceID: w.binding.SpaceID, aclID: aclID, headID: string(raw)}, nil
}
