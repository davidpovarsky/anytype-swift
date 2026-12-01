//go:build pinkha_loaded_account_witness

package storage

import "github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage"

// This forwarding seam preserves the actual initialized native provider. No
// caller-supplied owner, storage factory, fallback, or callback is accepted.
func (s *storageService) ValidateLocalSnapshotCapability(capability *anystorage.LocalSnapshotCapability) error {
	if s == nil || s.ClientStorage == nil {
		return anystorage.ErrSnapshotOwnership
	}
	owner, ok := s.ClientStorage.(anystorage.LocalSnapshotOwner)
	if !ok {
		return anystorage.ErrSnapshotOwnership
	}
	return owner.ValidateLocalSnapshotCapability(capability)
}
