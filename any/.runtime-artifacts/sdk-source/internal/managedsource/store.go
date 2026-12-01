package managedsource

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

type Prepared struct {
	Binding      Binding             `json:"binding"`
	Stage        string              `json:"stage"`
	ObjectID     string              `json:"objectId"`
	ChangeID     string              `json:"changeId"`
	Raw          []byte              `json:"raw"`
	Payload      []byte              `json:"payload"`
	Timestamp    int64               `json:"timestamp"`
	Parents      []string            `json:"parents"`
	RecordID     string              `json:"recordId"`
	Dependencies map[string][]string `json:"dependencies"`
}
type Store struct {
	db                      anystore.DB
	coll                    anystore.Collection
	account, network, space string
}

func Open(ctx context.Context, db anystore.DB, account, network, space string, create bool) (*Store, error) {
	if db == nil || !validString(account, 8192) || !validString(network, 8192) || !validString(space, 8192) {
		return nil, ErrScope
	}
	name := "_pinkha_managed_source_v1_" + Hash(account, network, space)
	var coll anystore.Collection
	var err error
	if create {
		coll, err = db.Collection(ctx, name)
	} else {
		coll, err = db.OpenCollection(ctx, name)
	}
	if errors.Is(err, anystore.ErrCollectionNotFound) {
		return nil, ErrNotFound
	}
	if err != nil {
		return nil, err
	}
	return &Store{db, coll, account, network, space}, nil
}
func (s *Store) Check(binding Binding) error {
	if s == nil || binding.Validate() != nil || binding.Identity.Scope.AccountID != s.account ||
		binding.Identity.Scope.NetworkID != s.network || binding.Identity.Scope.SpaceID != s.space {
		return ErrScope
	}
	return nil
}
func (s *Store) EnsureDurable(ctx context.Context) error {
	return s.db.Flush(ctx, 0, anystore.FlushModeCheckpointFull)
}
func journalKey(identity Identity, operation, stage string) (string, error) {
	if identity.Validate() != nil || !validString(operation, 8192) ||
		(stage != "input" && stage != "bootstrap" && stage != "projection" && stage != "title" && stage != "update" && stage != "adoption") {
		return "", ErrInvalid
	}
	return identity.Digest + "/" + Hash(operation) + "/" + stage, nil
}
func (s *Store) load(ctx context.Context, key string) ([]byte, error) {
	doc, err := s.coll.FindId(ctx, key)
	if errors.Is(err, anystore.ErrDocNotFound) {
		return nil, ErrNotFound
	}
	if err != nil {
		return nil, err
	}
	body := doc.Value().GetStringBytes("body")
	if len(body) == 0 || len(body) > MaxEntryBytes {
		return nil, ErrCorrupt
	}
	return bytes.Clone(body), nil
}
func (s *Store) insert(ctx context.Context, key string, body []byte) error {
	if len(body) == 0 || len(body) > MaxEntryBytes {
		return ErrCorrupt
	}
	arena := &anyenc.Arena{}
	row := arena.NewObject()
	row.Set("id", arena.NewString(key))
	row.Set("body", arena.NewString(string(body)))
	err := s.coll.Insert(ctx, row)
	if err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return err
	}
	actual, err := s.load(ctx, key)
	if err != nil {
		return err
	}
	if !bytes.Equal(body, actual) {
		return ErrCollision
	}
	return nil
}
func (s *Store) ReserveInput(ctx context.Context, binding Binding) error {
	if err := s.Check(binding); err != nil {
		return err
	}
	key, err := journalKey(binding.Identity, binding.Input.OperationID, "input")
	if err != nil {
		return err
	}
	body, err := json.Marshal(binding)
	if err != nil {
		return err
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	if err = s.reserveManifest(tx.Context(), binding); err != nil {
		return err
	}
	if err = s.insert(tx.Context(), key, body); err != nil {
		return err
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	return s.EnsureDurable(ctx)
}
func (s *Store) LoadInput(ctx context.Context, identity Identity, operation string) (Binding, error) {
	key, err := journalKey(identity, operation, "input")
	if err != nil {
		return Binding{}, err
	}
	body, err := s.load(ctx, key)
	if err != nil {
		return Binding{}, err
	}
	var binding Binding
	if json.Unmarshal(body, &binding) != nil || s.Check(binding) != nil || binding.Identity != identity ||
		binding.Input.OperationID != operation {
		return Binding{}, ErrCorrupt
	}
	canonical, _ := json.Marshal(binding)
	if !bytes.Equal(body, canonical) {
		return Binding{}, ErrCorrupt
	}
	return binding, nil
}
func (s *Store) LoadPrepared(ctx context.Context, binding Binding, stage string) (*Prepared, error) {
	if err := s.Check(binding); err != nil {
		return nil, err
	}
	key, err := journalKey(binding.Identity, binding.Input.OperationID, stage)
	if err != nil {
		return nil, err
	}
	body, err := s.load(ctx, key)
	if err != nil {
		return nil, err
	}
	var entry Prepared
	if json.Unmarshal(body, &entry) != nil || entry.Validate() != nil || !SameBinding(entry.Binding, binding) || entry.Stage != stage {
		return nil, ErrCorrupt
	}
	canonical, _ := json.Marshal(entry)
	if !bytes.Equal(body, canonical) {
		return nil, ErrCorrupt
	}
	return &entry, nil
}
func (e *Prepared) Validate() error {
	if e == nil || e.Binding.Validate() != nil || !validString(e.ObjectID, 1024) || !validString(e.ChangeID, 1024) ||
		e.Timestamp <= 0 || len(e.Raw) == 0 || len(e.Raw) > MaxEntryBytes/2 || len(e.Payload) == 0 || len(e.Payload) > MaxEntryBytes/2 ||
		len(e.Parents) == 0 || len(e.Parents) > 32 || !validString(e.RecordID, 1024) {
		return ErrCorrupt
	}
	if e.Stage != "bootstrap" && e.Stage != "projection" && e.Stage != "title" && e.Stage != "update" {
		return ErrCorrupt
	}
	root, err := NativeRoot(e.Binding.Identity)
	if err != nil || root.Id != e.ObjectID {
		return ErrScope
	}
	isTitle := e.Stage == "bootstrap" || e.Stage == "title"
	if isTitle && e.RecordID != e.ObjectID || !isTitle && e.RecordID != e.Binding.Identity.ProjectionID {
		return ErrCorrupt
	}
	return nil
}
func (s *Store) ReservePrepared(ctx context.Context, entry *Prepared) error {
	if entry.Validate() != nil || s.Check(entry.Binding) != nil {
		return ErrCorrupt
	}
	key, err := journalKey(entry.Binding.Identity, entry.Binding.Input.OperationID, entry.Stage)
	if err != nil {
		return err
	}
	body, err := json.Marshal(entry)
	if err != nil {
		return err
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	binding, err := s.LoadInput(tx.Context(), entry.Binding.Identity, entry.Binding.Input.OperationID)
	if err != nil {
		return err
	}
	if !SameBinding(binding, entry.Binding) {
		return ErrCollision
	}
	if err = s.insert(tx.Context(), key, body); err != nil {
		return err
	}
	if err = tx.Commit(); err != nil {
		return err
	}
	return s.EnsureDurable(ctx)
}
