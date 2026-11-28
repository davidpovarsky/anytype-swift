package upload

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"

	"github.com/anyproto/any-sync-sdk/internal/files/crypt"
	"github.com/anyproto/any-sync-sdk/internal/files/fetch"
	"github.com/anyproto/any-sync-sdk/internal/files/store"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync/commonfile/fileservice"
	"github.com/ipfs/go-cid"
)

const PreparedFileMaximumBytes = migrationintent.FileMaximumBytes

var ErrPreparedFileContent = migrationintent.ErrFileContent

// PreparedFile is private native staging state. File keys never appear in an
// HTTP receipt. No payload row, content-dedup entry, retry job or network call
// is created by StageMigrationFile.
type PreparedFile = migrationintent.FilePayload

type preparedContextReader struct {
	ctx    context.Context
	reader io.Reader
}

func (r preparedContextReader) Read(p []byte) (int, error) {
	if err := r.ctx.Err(); err != nil {
		return 0, err
	}
	return r.reader.Read(p)
}

// StageMigrationFile bounds bytes before ingestion, validates the complete
// plaintext hash, builds the ordinary encrypted UnixFS/CAR representation,
// pins it against eviction and proves a complete local decrypt/readback.
func (s *Service) StageMigrationFile(ctx context.Context, spaceID, intentID, fingerprint string, size int64, digest string, input io.Reader) (result PreparedFile, err error) {
	return s.stageMigrationFile(ctx, spaceID, intentID, fingerprint, size, digest, input, nil)
}

// StageReservedMigrationFile receives the original random key from the native
// write-ahead draft. Repeating an interrupted prepare regenerates the SAME
// encrypted bytes/root and may complete its own still-unpublished CAR.
func (s *Service) StageReservedMigrationFile(ctx context.Context, spaceID, intentID, fingerprint string, size int64, digest string, input io.Reader, key []byte) (PreparedFile, error) {
	if len(key) != fileKeySize {
		return PreparedFile{}, ErrPreparedFileContent
	}
	return s.stageMigrationFile(ctx, spaceID, intentID, fingerprint, size, digest, input, bytes.Clone(key))
}

func (s *Service) stageMigrationFile(ctx context.Context, spaceID, intentID, fingerprint string, size int64, digest string, input io.Reader, key []byte) (result PreparedFile, err error) {
	if ctx == nil || input == nil || size < payloads.InlineMaxSize || size > PreparedFileMaximumBytes {
		return result, ErrPreparedFileContent
	}
	for _, value := range []string{digest, intentID, fingerprint} {
		decoded, e := hex.DecodeString(value)
		if e != nil || len(decoded) != 32 || hex.EncodeToString(decoded) != value {
			return result, ErrPreparedFileContent
		}
	}
	if err = ctx.Err(); err != nil {
		return result, err
	}
	sp, err := fillSpool(s.store.TmpDir(), s.memSpool, io.LimitReader(preparedContextReader{ctx, input}, size+1))
	if err != nil {
		return result, err
	}
	defer sp.Close()
	if sp.Size() != size || hex.EncodeToString(sp.SHA256()) != digest {
		return result, ErrPreparedFileContent
	}
	if key == nil {
		key = make([]byte, fileKeySize)
		if _, err = rand.Read(key); err != nil {
			return result, err
		}
	}
	build, err := s.store.NewBuild(ctx, spaceID)
	if err != nil {
		return result, err
	}
	defer build.Discard()
	ct, err := crypt.NewEncryptReader(key, sp.Reader())
	if err != nil {
		return result, err
	}
	node, err := fileservice.NewFileHandler(build.Blockstore()).AddFile(ctx, ct)
	if err != nil {
		return result, err
	}
	root := node.Cid()
	// The reserved key can encounter its own interrupted preparation. Never
	// borrow a published root or overwrite an unrelated root/pin.
	info, e := s.store.Info(ctx, spaceID, root)
	if e != nil && !errors.Is(e, store.ErrNotFound) {
		return result, e
	}
	if e == nil && len(info.Refs) != 0 {
		return result, ErrPreparedFileContent
	}
	if err = s.store.PinPreparedPayload(ctx, spaceID, root, intentID, fingerprint); err != nil {
		return result, err
	}
	// Keep this exact pin on interruption. The already durable native draft
	// retains the key/spec needed to retry without another content identity.
	if _, err = build.Finalize(ctx, root); err != nil {
		return result, err
	}
	result = PreparedFile{RootCID: root.String(), Key: key, Size: size, SHA256: digest, IntentID: intentID, Fingerprint: fingerprint}
	if err = s.VerifyMigrationFile(ctx, spaceID, result); err != nil {
		return PreparedFile{}, err
	}
	if err = s.store.FlushPreparedPayload(ctx, spaceID, root, intentID, fingerprint); err != nil {
		return PreparedFile{}, err
	}
	return result, nil
}

// VerifyMigrationFile has no remote fallback. Every encrypted CAR block and
// the full plaintext stream must be present and match before native commit.
func (s *Service) VerifyMigrationFile(ctx context.Context, spaceID string, p PreparedFile) error {
	if err := p.Validate(); err != nil {
		return err
	}
	root, _ := cid.Decode(p.RootCID)
	info, err := s.store.Info(ctx, spaceID, root)
	if err != nil {
		return err
	}
	if info.State != store.StateComplete || info.Sections == 0 || info.Present != info.Sections {
		return store.ErrNoBytes
	}
	f, err := fetch.New(s.store, nil).Open(ctx, spaceID, root, p.Key, false, "")
	if err != nil {
		return err
	}
	defer f.Close()
	h := sha256.New()
	n, err := io.Copy(h, io.LimitReader(preparedContextReader{ctx, f}, p.Size+1))
	if err != nil {
		return err
	}
	if n != p.Size || hex.EncodeToString(h.Sum(nil)) != p.SHA256 {
		return ErrPreparedFileContent
	}
	return nil
}

// AdoptMigrationFile is called only after the exact prepared native row has
// been read back. The pin remains until local refs, dedup and the durable job
// have all been established; any failure can repeat this same adoption.
func (s *Service) AdoptMigrationFile(ctx context.Context, spaceID, ownerID, fileID string, p PreparedFile) error {
	if ownerID == "" || fileID == "" {
		return ErrPreparedFileContent
	}
	if err := s.VerifyMigrationFile(ctx, spaceID, p); err != nil {
		return err
	}
	root, _ := cid.Decode(p.RootCID)
	complete, err := s.store.PreparedPayloadAdopted(ctx, spaceID, root, fileID, p.IntentID, p.Fingerprint)
	if err != nil || complete {
		return err
	}
	if err := s.store.AddRefs(ctx, spaceID, root, fileID); err != nil {
		return err
	}
	digest, _ := hex.DecodeString(p.SHA256)
	if err := s.store.RecordContent(ctx, spaceID, digest, root, fileID, ownerID); err != nil {
		return err
	}
	if s.queue != nil {
		if err := s.queue.Enqueue(ctx, KindDurable, spaceID, fileID); err != nil {
			return err
		}
	}
	return s.store.CompletePreparedPayloadAdoption(ctx, spaceID, root, fileID, p.IntentID, p.Fingerprint)
}

func (s *Service) MigrationFileAdopted(ctx context.Context, spaceID, fileID string, p PreparedFile) (bool, error) {
	if err := s.VerifyMigrationFile(ctx, spaceID, p); err != nil {
		return false, err
	}
	root, _ := cid.Decode(p.RootCID)
	return s.store.PreparedPayloadAdopted(ctx, spaceID, root, fileID, p.IntentID, p.Fingerprint)
}
