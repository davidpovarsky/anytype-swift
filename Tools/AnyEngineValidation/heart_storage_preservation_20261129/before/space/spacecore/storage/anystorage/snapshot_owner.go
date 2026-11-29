//go:build pinkha_loaded_account_witness

package anystorage

// LocalSnapshotOwner is an optional capability-to-provider binding. It never
// opens storage or constructs a caller-selected owner or lease.
type LocalSnapshotOwner interface {
	ValidateLocalSnapshotCapability(*LocalSnapshotCapability) error
}

func (s *storageService) ValidateLocalSnapshotCapability(capability *LocalSnapshotCapability) error {
	if s == nil || capability == nil || capability.handle == nil {
		return ErrSnapshotOwnership
	}
	h := capability.handle
	if h.service != s || h.owner != &s.snapshots {
		return ErrSnapshotOwnership
	}
	s.snapshots.mu.Lock()
	defer s.snapshots.mu.Unlock()
	return s.snapshots.currentLocked(h)
}
