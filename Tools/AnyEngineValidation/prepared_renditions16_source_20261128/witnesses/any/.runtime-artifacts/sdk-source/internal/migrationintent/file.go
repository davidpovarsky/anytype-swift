package migrationintent

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
)

// The random file key is reserved before the first body read. A crash during
// staging therefore reuses the same key, verified plaintext and content root,
// rather than orphaning a succession of unrelated encrypted copies.
type FileDraft struct {
	Prepared
	Key []byte `json:"key"`
}

func (s *Store) validateFileDraft(d *FileDraft) error {
	if d == nil || d.Kind != FileKind || d.Stage != "file-draft" || len(d.Key) != 32 {
		return ErrCorrupt
	}
	fp, err := s.FileFingerprint(d.Binding, d.Spec, d.SourceSpec)
	if err != nil || fp != d.Fingerprint || d.SpecSHA256 != Digest(d.SourceSpec) {
		return ErrCorrupt
	}
	return nil
}

func (s *Store) LoadFileDraft(ctx context.Context, intentID string) (*FileDraft, error) {
	if !validHex(intentID) {
		return nil, ErrScope
	}
	var d FileDraft
	if err := s.read(ctx, "intent/"+intentID+"/file-draft", &d); err != nil {
		return nil, err
	}
	if d.Binding.IntentID != intentID {
		return nil, ErrCorrupt
	}
	if err := s.validateFileDraft(&d); err != nil {
		return nil, err
	}
	if err := s.checkBindings(ctx, &d.Prepared); err != nil {
		return nil, err
	}
	return &d, nil
}

func (s *Store) ReserveFileDraft(ctx context.Context, input Prepared) (*FileDraft, error) {
	input.Kind, input.Stage = FileKind, "file-draft"
	d := &FileDraft{Prepared: input, Key: make([]byte, 32)}
	if _, err := rand.Read(d.Key); err != nil {
		return nil, err
	}
	if err := s.validateFileDraft(d); err != nil {
		return nil, err
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	tc := tx.Context()
	if err = s.bindPlan(tc, d.Binding); err != nil {
		return nil, err
	}
	if err = s.bindIntent(tc, &d.Prepared); err != nil {
		return nil, err
	}
	if err = s.insert(tc, "intent/"+d.Binding.IntentID+"/file-draft", d); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.LoadFileDraft(tc, d.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if stored.Binding != d.Binding || stored.Fingerprint != d.Fingerprint {
		return nil, ErrCollision
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, err
	}
	return stored, nil
}

const FileKind = "file"
const fileStage = "file"

// FileSpec describes one ordinary full-tier original. The separately streamed
// body must match this size and digest before any native file row is reserved.
type FileSpec struct {
	OwnerObjectID string `json:"ownerObjectId"`
	Name          string `json:"name"`
	Mime          string `json:"mime"`
	Size          int64  `json:"size"`
	ContentSHA256 string `json:"contentSHA256"`
}

func (s FileSpec) Validate() error {
	if s.OwnerObjectID == "" || len(s.OwnerObjectID) > 256 ||
		!utf8.ValidString(s.Name) || !utf8.ValidString(s.Mime) ||
		len(s.Name) > 1024 || len(s.Mime) > 255 || strings.ContainsRune(s.Name, 0) || strings.ContainsRune(s.Mime, 0) ||
		s.Size < payloads.InlineMaxSize || s.Size > FileMaximumBytes || !validHex(s.ContentSHA256) {
		return ErrScope
	}
	return nil
}

// File reserves the exact deterministic native derived root AND its
// first signed file row atomically. Neither root registration nor row append
// is allowed before this immutable entry and its checkpoint succeed.
type File struct {
	Prepared
	RootRaw       []byte      `json:"rootRaw"`
	OwnerObjectID string      `json:"ownerObjectId"`
	ReadKeyID     string      `json:"readKeyId"`
	ACLHeadID     string      `json:"aclHeadId"`
	ContentSHA256 string      `json:"contentSHA256"`
	Size          int64       `json:"size"`
	Staged        FilePayload `json:"staged"`
}

func (s *Store) FileFingerprint(binding Binding, spec, sourceSpec []byte) (string, error) {
	if err := s.Check(binding); err != nil {
		return "", err
	}
	var input FileSpec
	if len(spec) == 0 || len(spec) > 32<<10 || json.Unmarshal(spec, &input) != nil || input.Validate() != nil ||
		len(sourceSpec) == 0 || len(sourceSpec) > 1<<20 || !json.Valid(sourceSpec) || ValidateNumbers(sourceSpec) != nil {
		return "", ErrCorrupt
	}
	h := sha256.New()
	for _, v := range []string{Contract, binding.AccountID, binding.SpaceID, binding.StoreID, binding.PlanID, binding.PlanSHA256, binding.IntentID, binding.SourceKey, FileKind, Digest(spec), Digest(sourceSpec)} {
		var n [8]byte
		binary.BigEndian.PutUint64(n[:], uint64(len(v)))
		h.Write(n[:])
		h.Write([]byte(v))
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func fileKey(intentID string) (string, error) {
	if !validHex(intentID) {
		return "", ErrScope
	}
	// Distinct from root/bootstrap/block; the shared intent identity still
	// rejects reuse of this same intent ID by any other kind in either order.
	return "intent/" + intentID + "/" + fileStage, nil
}

func (s *Store) validateFile(e *File) error {
	if e == nil || s.Check(e.Binding) != nil || e.Kind != FileKind || e.Stage != fileStage ||
		len(e.RootRaw) == 0 || len(e.RootRaw) > 16<<10 || len(e.Raw) == 0 || len(e.Raw) > 32<<10 ||
		len(e.Payload) == 0 || len(e.Payload) > 24<<10 || e.ObjectID == "" || e.ChangeID == "" ||
		e.OwnerObjectID == "" || e.ReadKeyID == "" || e.ACLHeadID == "" || e.Timestamp <= 0 ||
		len(e.RecordIDs) != 1 || e.RecordIDs[0] == "" || len(e.Dependencies) != 2 ||
		len(e.Dependencies[e.OwnerObjectID]) == 0 || len(e.Dependencies[e.ObjectID]) == 0 {
		return ErrCorrupt
	}
	var spec FileSpec
	if json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil || spec.OwnerObjectID != e.OwnerObjectID ||
		spec.ContentSHA256 != e.ContentSHA256 || spec.Size != e.Size || e.Staged.Validate() != nil || e.Staged.Size != e.Size || e.Staged.SHA256 != e.ContentSHA256 || e.Staged.IntentID != e.Binding.IntentID || e.Staged.Fingerprint != e.Fingerprint {
		return ErrCorrupt
	}
	fp, err := s.FileFingerprint(e.Binding, e.Spec, e.SourceSpec)
	if err != nil || fp != e.Fingerprint || e.SpecSHA256 != Digest(e.SourceSpec) {
		return ErrCorrupt
	}
	return nil
}

func (s *Store) LoadFile(ctx context.Context, intentID string) (*File, error) {
	key, err := fileKey(intentID)
	if err != nil {
		return nil, err
	}
	var e File
	if err = s.read(ctx, key, &e); err != nil {
		return nil, err
	}
	if e.Binding.IntentID != intentID {
		return nil, ErrCorrupt
	}
	if err = s.validateFile(&e); err != nil {
		return nil, err
	}
	if err = s.checkBindings(ctx, &e.Prepared); err != nil {
		return nil, err
	}
	return &e, nil
}

func (s *Store) ReserveFile(ctx context.Context, proposed *File) (*File, error) {
	if err := s.validateFile(proposed); err != nil {
		return nil, err
	}
	draft, err := s.LoadFileDraft(ctx, proposed.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if draft.Binding != proposed.Binding || draft.Fingerprint != proposed.Fingerprint || !bytes.Equal(draft.Key, proposed.Staged.Key) {
		return nil, ErrCollision
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	txCtx := tx.Context()
	if err = s.bindPlan(txCtx, proposed.Binding); err != nil {
		return nil, err
	}
	if err = s.bindIntent(txCtx, &proposed.Prepared); err != nil {
		return nil, err
	}
	key, _ := fileKey(proposed.Binding.IntentID)
	if err = s.insert(txCtx, key, proposed); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.LoadFile(txCtx, proposed.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if stored.Binding != proposed.Binding || stored.Fingerprint != proposed.Fingerprint ||
		!bytes.Equal(stored.Spec, proposed.Spec) || !bytes.Equal(stored.SourceSpec, proposed.SourceSpec) {
		return nil, ErrCollision
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, fmt.Errorf("file prepared durability: %w", err)
	}
	return stored, nil
}
