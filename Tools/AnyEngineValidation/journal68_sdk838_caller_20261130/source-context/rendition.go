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

// RenditionKind is separate from both original file kinds. Old original
// fingerprints, ledger keys, body contracts and signed payloads are unchanged.
const RenditionKind = "fileRenditionV1"
const RenditionContract = "pinkha-native-prepared-rendition-v1"
const renditionStage = "file-rendition"
const renditionDraftStage = "file-rendition-draft"

var ErrRenditionAmbiguous = errors.New("migration rendition: original and tag have multiple live rows")

// RenditionOriginal names an exact immutable preparation, not an arbitrary
// native file ID. Its complete destination/plan binding must equal the new
// intent's binding; this first contract does not admit cross-plan reuse.
type RenditionOriginal struct {
	Kind         string "json:\"kind\""
	IntentID     string "json:\"intentId\""
	Fingerprint  string "json:\"fingerprint\""
	FileID       string "json:\"fileId\""
	SourceKey    string "json:\"sourceKey\""
	SpecSHA256   string "json:\"specSHA256\""
}

func (r RenditionOriginal) Validate() error {
	if (r.Kind != FileKind && r.Kind != InlineFileKind) || !validHex(r.IntentID) ||
		!validHex(r.Fingerprint) || !validHex(r.SpecSHA256) ||
		r.FileID == "" || len(r.FileID) > 512 || !utf8.ValidString(r.FileID) || strings.ContainsRune(r.FileID, 0) ||
		r.SourceKey == "" || len(r.SourceKey) > 4096 || !utf8.ValidString(r.SourceKey) || strings.ContainsRune(r.SourceKey, 0) {
		return ErrScope
	}
	return nil
}

// RenditionSpec deliberately does not decode or sniff its content. For
// example, a captured EXIF member may carry the input image's MIME while its
// bytes are JSON. Variant is an explicit non-original native sibling tag.
type RenditionSpec struct {
	OwnerObjectID string             "json:\"ownerObjectId\""
	Original      RenditionOriginal  "json:\"original\""
	Variant       string             "json:\"variant\""
	Name          string             "json:\"name\""
	Mime          string             "json:\"mime\""
	Size          int64              "json:\"size\""
	ContentSHA256 string             "json:\"contentSHA256\""
}

func ValidRenditionTag(value string) bool {
	if value == "" || value == "original" || len(value) > 128 || !utf8.ValidString(value) {
		return false
	}
	for _, r := range value {
		if r < 0x20 || r == 0x7f {
			return false
		}
	}
	return true
}

func (s RenditionSpec) Validate() error {
	if s.Original.Validate() != nil || !ValidRenditionTag(s.Variant) ||
		s.OwnerObjectID == "" || len(s.OwnerObjectID) > 256 || !utf8.ValidString(s.OwnerObjectID) || strings.ContainsRune(s.OwnerObjectID, 0) ||
		!utf8.ValidString(s.Name) || !utf8.ValidString(s.Mime) ||
		len(s.Name) > 1024 || len(s.Mime) > 255 || strings.ContainsRune(s.Name, 0) || strings.ContainsRune(s.Mime, 0) ||
		s.Size < 0 || s.Size > FileMaximumBytes || !validHex(s.ContentSHA256) {
		return ErrScope
	}
	return nil
}

type RenditionOriginalRecord struct {
	File   *File
	Inline *InlineFile
}

func (r RenditionOriginalRecord) Base() *Prepared {
	if r.File != nil && r.Inline == nil {
		return &r.File.Prepared
	}
	if r.Inline != nil && r.File == nil {
		return &r.Inline.Prepared
	}
	return nil
}

func (r RenditionOriginalRecord) OwnerID() string {
	if r.File != nil && r.Inline == nil {
		return r.File.OwnerObjectID
	}
	if r.Inline != nil && r.File == nil {
		return r.Inline.OwnerObjectID
	}
	return ""
}

func sameRenditionPlan(a, b Binding) bool {
	return a.AccountID == b.AccountID && a.SpaceID == b.SpaceID && a.StoreID == b.StoreID &&
		a.PlanID == b.PlanID && a.PlanSHA256 == b.PlanSHA256
}

// LoadRenditionOriginal proves only private-ledger identity. The native caller
// must separately observe the original's current signed row under the same
// owner/carrier locks before preparation, status and commit.
func (s *Store) LoadRenditionOriginal(ctx context.Context, binding Binding, spec RenditionSpec) (RenditionOriginalRecord, error) {
	var result RenditionOriginalRecord
	if s.Check(binding) != nil || spec.Validate() != nil || spec.Original.IntentID == binding.IntentID {
		return result, ErrScope
	}
	var err error
	switch spec.Original.Kind {
	case FileKind:
		result.File, err = s.LoadFile(ctx, spec.Original.IntentID)
	case InlineFileKind:
		result.Inline, err = s.LoadInlineFile(ctx, spec.Original.IntentID)
	default:
		return result, ErrScope
	}
	if err != nil {
		return RenditionOriginalRecord{}, err
	}
	base := result.Base()
	if base == nil || !sameRenditionPlan(binding, base.Binding) || result.OwnerID() != spec.OwnerObjectID ||
		base.Kind != spec.Original.Kind || base.Binding.IntentID != spec.Original.IntentID ||
		base.Binding.SourceKey != spec.Original.SourceKey || base.Fingerprint != spec.Original.Fingerprint ||
		base.SpecSHA256 != spec.Original.SpecSHA256 || len(base.RecordIDs) != 1 || base.RecordIDs[0] != spec.Original.FileID {
		return RenditionOriginalRecord{}, ErrCollision
	}
	return result, nil
}

func (s *Store) RenditionFingerprint(binding Binding, spec, sourceSpec []byte) (string, error) {
	if err := s.Check(binding); err != nil {
		return "", err
	}
	var input RenditionSpec
	if len(spec) == 0 || len(spec) > 32<<10 || json.Unmarshal(spec, &input) != nil || input.Validate() != nil ||
		len(sourceSpec) == 0 || len(sourceSpec) > 1<<20 || !json.Valid(sourceSpec) || ValidateNumbers(sourceSpec) != nil {
		return "", ErrCorrupt
	}
	h := sha256.New()
	for _, v := range []string{Contract, RenditionContract, binding.AccountID, binding.SpaceID, binding.StoreID,
		binding.PlanID, binding.PlanSHA256, binding.IntentID, binding.SourceKey, RenditionKind, Digest(spec), Digest(sourceSpec)} {
		var n [8]byte
		binary.BigEndian.PutUint64(n[:], uint64(len(v)))
		h.Write(n[:])
		h.Write([]byte(v))
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

type renditionTagClaim struct {
	Binding      Binding "json:\"binding\""
	Fingerprint  string  "json:\"fingerprint\""
	OwnerID      string  "json:\"ownerId\""
	OriginalID   string  "json:\"originalId\""
	Variant      string  "json:\"variant\""
}

func renditionTagKey(spec RenditionSpec) string {
	h := sha256.New()
	for _, value := range []string{RenditionContract + "/tag", spec.OwnerObjectID, spec.Original.FileID, spec.Variant} {
		var n [8]byte
		binary.BigEndian.PutUint64(n[:], uint64(len(value)))
		h.Write(n[:])
		h.Write([]byte(value))
	}
	return "rendition-tag/" + hex.EncodeToString(h.Sum(nil))
}

func renditionClaim(e *Prepared, spec RenditionSpec) renditionTagClaim {
	return renditionTagClaim{Binding: e.Binding, Fingerprint: e.Fingerprint, OwnerID: spec.OwnerObjectID,
		OriginalID: spec.Original.FileID, Variant: spec.Variant}
}

func (s *Store) checkRenditionTag(ctx context.Context, e *Prepared, spec RenditionSpec) error {
	var got renditionTagClaim
	if err := s.read(ctx, renditionTagKey(spec), &got); err != nil || got != renditionClaim(e, spec) {
		return ErrCorrupt
	}
	return nil
}

func (s *Store) bindRenditionTag(ctx context.Context, e *Prepared, spec RenditionSpec) error {
	want := renditionClaim(e, spec)
	if err := s.insert(ctx, renditionTagKey(spec), want); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return err
	}
	var got renditionTagClaim
	if err := s.read(ctx, renditionTagKey(spec), &got); err != nil {
		return err
	}
	if got != want {
		return ErrCollision
	}
	return nil
}

// The first durable draft owns this local tag reservation and, for full-tier
// bytes, the random encryption key. This is not a cross-device uniqueness
// guarantee: every native status/commit must also reject observed ambiguity.
type RenditionDraft struct {
	Prepared
	Key []byte "json:\"key,omitempty\""
}

func (s *Store) validateRenditionDraft(d *RenditionDraft) (RenditionSpec, error) {
	var spec RenditionSpec
	if d == nil || d.Kind != RenditionKind || d.Stage != renditionDraftStage ||
		json.Unmarshal(d.Spec, &spec) != nil || spec.Validate() != nil ||
		(spec.Size >= payloads.InlineMaxSize && len(d.Key) != 32) ||
		(spec.Size < payloads.InlineMaxSize && len(d.Key) != 0) {
		return spec, ErrCorrupt
	}
	fp, err := s.RenditionFingerprint(d.Binding, d.Spec, d.SourceSpec)
	if err != nil || fp != d.Fingerprint || d.SpecSHA256 != Digest(d.SourceSpec) {
		return spec, ErrCorrupt
	}
	return spec, nil
}

func renditionKey(intentID, stage string) (string, error) {
	if !validHex(intentID) || (stage != renditionStage && stage != renditionDraftStage) {
		return "", ErrScope
	}
	return "intent/" + intentID + "/" + stage, nil
}

func (s *Store) LoadRenditionDraft(ctx context.Context, intentID string) (*RenditionDraft, error) {
	key, err := renditionKey(intentID, renditionDraftStage)
	if err != nil {
		return nil, err
	}
	var d RenditionDraft
	if err = s.read(ctx, key, &d); err != nil {
		return nil, err
	}
	spec, err := s.validateRenditionDraft(&d)
	if err != nil || d.Binding.IntentID != intentID {
		return nil, ErrCorrupt
	}
	if err = s.checkBindings(ctx, &d.Prepared); err != nil {
		return nil, err
	}
	if err = s.checkRenditionTag(ctx, &d.Prepared, spec); err != nil {
		return nil, err
	}
	if _, err = s.LoadRenditionOriginal(ctx, d.Binding, spec); err != nil {
		return nil, err
	}
	return &d, nil
}

func (s *Store) ReserveRenditionDraft(ctx context.Context, input Prepared) (*RenditionDraft, error) {
	input.Kind, input.Stage = RenditionKind, renditionDraftStage
	d := &RenditionDraft{Prepared: input}
	var spec RenditionSpec
	if json.Unmarshal(input.Spec, &spec) != nil || spec.Validate() != nil {
		return nil, ErrCorrupt
	}
	if spec.Size >= payloads.InlineMaxSize {
		d.Key = make([]byte, 32)
		if _, err := rand.Read(d.Key); err != nil {
			return nil, err
		}
	}
	if _, err := s.validateRenditionDraft(d); err != nil {
		return nil, err
	}
	if _, err := s.LoadRenditionOriginal(ctx, d.Binding, spec); err != nil {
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
	if err = s.bindRenditionTag(tc, &d.Prepared, spec); err != nil {
		return nil, err
	}
	key, _ := renditionKey(d.Binding.IntentID, renditionDraftStage)
	if err = s.insert(tc, key, d); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.LoadRenditionDraft(tc, d.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if stored.Binding != d.Binding || stored.Fingerprint != d.Fingerprint ||
		!bytes.Equal(stored.Spec, d.Spec) || !bytes.Equal(stored.SourceSpec, d.SourceSpec) {
		return nil, ErrCollision
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, fmt.Errorf("rendition draft durability: %w", err)
	}
	return stored, nil
}

// Rendition reserves one signed sibling row in an already existing payloads
// root. The original is mandatory, so this route never creates a new root.
type Rendition struct {
	Prepared
	RootRaw        []byte       "json:\"rootRaw\""
	OwnerObjectID  string       "json:\"ownerObjectId\""
	OriginalFileID string       "json:\"originalFileId\""
	Variant        string       "json:\"variant\""
	ReadKeyID      string       "json:\"readKeyId\""
	ACLHeadID      string       "json:\"aclHeadId\""
	ContentSHA256  string       "json:\"contentSHA256\""
	Size           int64        "json:\"size\""
	InlineContent  []byte       "json:\"inlineContent,omitempty\""
	Staged         *FilePayload "json:\"staged,omitempty\""
}

func (s *Store) validateRendition(e *Rendition) (RenditionSpec, error) {
	var spec RenditionSpec
	if e == nil || s.Check(e.Binding) != nil || e.Kind != RenditionKind || e.Stage != renditionStage ||
		len(e.RootRaw) == 0 || len(e.RootRaw) > 16<<10 || len(e.Raw) == 0 || len(e.Raw) > 32<<10 ||
		len(e.Payload) == 0 || len(e.Payload) > 24<<10 || e.ObjectID == "" || e.ChangeID == "" ||
		e.OwnerObjectID == "" || e.ReadKeyID == "" || e.ACLHeadID == "" || e.Timestamp <= 0 ||
		len(e.RecordIDs) != 1 || e.RecordIDs[0] == "" || e.RecordIDs[0] == e.OriginalFileID ||
		len(e.Dependencies) != 2 || len(e.Dependencies[e.OwnerObjectID]) == 0 || len(e.Dependencies[e.ObjectID]) == 0 {
		return spec, ErrCorrupt
	}
	if json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil || spec.OwnerObjectID != e.OwnerObjectID ||
		spec.Original.FileID != e.OriginalFileID || spec.Variant != e.Variant ||
		spec.ContentSHA256 != e.ContentSHA256 || spec.Size != e.Size {
		return spec, ErrCorrupt
	}
	if e.Size < payloads.InlineMaxSize {
		if e.Staged != nil || int64(len(e.InlineContent)) != e.Size || Digest(e.InlineContent) != e.ContentSHA256 {
			return spec, ErrCorrupt
		}
	} else if len(e.InlineContent) != 0 || e.Staged == nil || e.Staged.Validate() != nil ||
		e.Staged.Size != e.Size || e.Staged.SHA256 != e.ContentSHA256 ||
		e.Staged.IntentID != e.Binding.IntentID || e.Staged.Fingerprint != e.Fingerprint {
		return spec, ErrCorrupt
	}
	fp, err := s.RenditionFingerprint(e.Binding, e.Spec, e.SourceSpec)
	if err != nil || fp != e.Fingerprint || e.SpecSHA256 != Digest(e.SourceSpec) {
		return spec, ErrCorrupt
	}
	return spec, nil
}

func (s *Store) LoadRendition(ctx context.Context, intentID string) (*Rendition, error) {
	key, err := renditionKey(intentID, renditionStage)
	if err != nil {
		return nil, err
	}
	var e Rendition
	if err = s.read(ctx, key, &e); err != nil {
		return nil, err
	}
	spec, err := s.validateRendition(&e)
	if err != nil || e.Binding.IntentID != intentID {
		return nil, ErrCorrupt
	}
	if err = s.checkBindings(ctx, &e.Prepared); err != nil {
		return nil, err
	}
	if err = s.checkRenditionTag(ctx, &e.Prepared, spec); err != nil {
		return nil, err
	}
	if _, err = s.LoadRenditionOriginal(ctx, e.Binding, spec); err != nil {
		return nil, err
	}
	return &e, nil
}

func (s *Store) ReserveRendition(ctx context.Context, proposed *Rendition) (*Rendition, error) {
	spec, err := s.validateRendition(proposed)
	if err != nil {
		return nil, err
	}
	draft, err := s.LoadRenditionDraft(ctx, proposed.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if draft.Binding != proposed.Binding || draft.Fingerprint != proposed.Fingerprint ||
		!bytes.Equal(draft.Spec, proposed.Spec) || !bytes.Equal(draft.SourceSpec, proposed.SourceSpec) ||
		(proposed.Staged != nil && !bytes.Equal(draft.Key, proposed.Staged.Key)) {
		return nil, ErrCollision
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	tc := tx.Context()
	if err = s.bindPlan(tc, proposed.Binding); err != nil {
		return nil, err
	}
	if err = s.bindIntent(tc, &proposed.Prepared); err != nil {
		return nil, err
	}
	if err = s.bindRenditionTag(tc, &proposed.Prepared, spec); err != nil {
		return nil, err
	}
	key, _ := renditionKey(proposed.Binding.IntentID, renditionStage)
	if err = s.insert(tc, key, proposed); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.LoadRendition(tc, proposed.Binding.IntentID)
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
		return nil, fmt.Errorf("rendition prepared durability: %w", err)
	}
	return stored, nil
}
