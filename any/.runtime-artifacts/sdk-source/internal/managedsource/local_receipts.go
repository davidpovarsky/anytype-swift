package managedsource

import (
	"bytes"
	"context"
	"encoding/json"
	"slices"
)

type operationManifest struct {
	Contract, AccountID, NetworkID, SpaceID, ProviderID, WorkspaceID, SourceNamespace, OperationID, PayloadHash string
}

func manifest(binding Binding) (string, []byte, error) {
	scope := binding.Identity.Scope
	value := operationManifest{Contract, scope.AccountID, scope.NetworkID, scope.SpaceID,
		scope.Key.ProviderID, scope.Key.WorkspaceID, scope.Key.SourceNamespace, binding.Input.OperationID, binding.Input.PayloadHash}
	body, err := json.Marshal(value)
	key := "manifest/" + Hash(scope.Key.ProviderID, scope.Key.WorkspaceID, scope.Key.SourceNamespace, binding.Input.OperationID)
	return key, body, err
}
func (s *Store) reserveManifest(ctx context.Context, binding Binding) error {
	key, body, err := manifest(binding)
	if err != nil {
		return err
	}
	return s.insert(ctx, key, body)
}

// CheckManifest never creates a row. No local row proves a global absence.
func (s *Store) CheckManifest(ctx context.Context, binding Binding) error {
	if err := s.Check(binding); err != nil {
		return err
	}
	key, expected, err := manifest(binding)
	if err != nil {
		return err
	}
	actual, err := s.load(ctx, key)
	if err != nil {
		return err
	}
	if !bytes.Equal(actual, expected) {
		return ErrCollision
	}
	return nil
}

// Adoption is a protected LOCAL observation. It is not a signed remote operation.
type Adoption struct {
	Binding       Binding  `json:"binding"`
	ObjectID      string   `json:"objectId"`
	Heads         []string `json:"heads"`
	Revision      string   `json:"revision"`
	ProofChangeID string   `json:"proofChangeId"`
}

func (a *Adoption) Validate() error {
	if a == nil || a.Binding.Validate() != nil || a.Binding.Input.Previous != nil ||
		!validString(a.ProofChangeID, 1024) || len(a.Heads) == 0 || len(a.Heads) > 32 {
		return ErrCorrupt
	}
	root, err := NativeRoot(a.Binding.Identity)
	if err != nil || root.Id != a.ObjectID {
		return ErrScope
	}
	for _, head := range a.Heads {
		if !validString(head, 1024) {
			return ErrCorrupt
		}
	}
	if !slices.IsSorted(a.Heads) {
		return ErrCorrupt
	}
	revision, err := Revision(a.Binding.Identity, a.ObjectID, a.Heads)
	if err != nil || revision != a.Revision {
		return ErrCorrupt
	}
	return nil
}
func (s *Store) LoadAdoption(ctx context.Context, binding Binding) (*Adoption, error) {
	if err := s.Check(binding); err != nil {
		return nil, err
	}
	key, err := journalKey(binding.Identity, binding.Input.OperationID, "adoption")
	if err != nil {
		return nil, err
	}
	body, err := s.load(ctx, key)
	if err != nil {
		return nil, err
	}
	var value Adoption
	if json.Unmarshal(body, &value) != nil || value.Validate() != nil || !SameBinding(value.Binding, binding) {
		return nil, ErrCorrupt
	}
	canonical, _ := json.Marshal(value)
	if !bytes.Equal(canonical, body) {
		return nil, ErrCorrupt
	}
	return &value, nil
}
func (s *Store) ReserveAdoption(ctx context.Context, value *Adoption) error {
	if value.Validate() != nil || s.Check(value.Binding) != nil {
		return ErrCorrupt
	}
	key, err := journalKey(value.Binding.Identity, value.Binding.Input.OperationID, "adoption")
	if err != nil {
		return err
	}
	body, err := json.Marshal(value)
	if err != nil {
		return err
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	saved, err := s.LoadInput(tx.Context(), value.Binding.Identity, value.Binding.Input.OperationID)
	if err != nil {
		return err
	}
	if !SameBinding(saved, value.Binding) {
		return ErrCollision
	}
	if err = s.CheckManifest(tx.Context(), value.Binding); err != nil {
		return err
	}
	// A prepared native dispatch cannot be silently reclassified as adoption.
	for _, stage := range []string{"bootstrap", "projection", "title", "update"} {
		if _, readErr := s.LoadPrepared(tx.Context(), value.Binding, stage); readErr == nil {
			return ErrUnknown
		} else if readErr != ErrNotFound {
			return readErr
		}
	}
	if err = s.insert(tx.Context(), key, body); err != nil {
		return err
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	return s.EnsureDurable(ctx)
}
