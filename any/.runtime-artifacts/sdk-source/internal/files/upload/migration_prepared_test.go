package upload

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"path/filepath"
	"strings"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-sync-sdk/internal/files/store"
	"github.com/ipfs/go-cid"
	"github.com/stretchr/testify/require"
)

func preparedDigest(content []byte) string {
	h := sha256.Sum256(content)
	return hex.EncodeToString(h[:])
}

func TestMigrationPreparedFileStagesActualCARWithoutPublishingAndPinsBytes(t *testing.T) {
	ctx := context.Background()
	broker := &fakeBroker{}
	s, st := newService(t, broker)
	s.memSpool = 64 // Force the streaming spill path with a real multi-block CAR.
	content := testContent(2 << 20)
	prepared, err := s.StageMigrationFile(ctx, spaceId, strings.Repeat("1", 64), strings.Repeat("2", 64), int64(len(content)), preparedDigest(content), bytes.NewReader(content))
	require.NoError(t, err)
	require.NoError(t, s.VerifyMigrationFile(ctx, spaceId, prepared))
	root, err := cid.Decode(prepared.RootCID)
	require.NoError(t, err)
	info, err := st.Info(ctx, spaceId, root)
	require.NoError(t, err)
	require.Greater(t, info.Sections, 1)
	require.Empty(t, info.Refs, "no native file identity has been published")
	_, dedup, err := st.LookupContent(ctx, spaceId, sha256Bytes(content))
	require.NoError(t, err)
	require.False(t, dedup)
	require.Zero(t, broker.uploads)
	require.Zero(t, broker.signs)
	require.ErrorIs(t, st.Offload(ctx, spaceId, root), store.ErrPreparedPayloadPinned)
	require.ErrorIs(t, st.Delete(ctx, spaceId, root), store.ErrPreparedPayloadPinned)
	require.ErrorIs(t, st.ReleasePreparedPayload(ctx, spaceId, root, strings.Repeat("3", 64), prepared.Fingerprint), store.ErrPreparedPayloadPinned)
	require.NoError(t, s.VerifyMigrationFile(ctx, spaceId, prepared))
	changed := prepared
	changed.Key = bytes.Clone(prepared.Key)
	changed.Key[0] ^= 1
	require.Error(t, s.VerifyMigrationFile(ctx, spaceId, changed))
	require.Error(t, s.VerifyMigrationFile(ctx, "other-space", prepared))
}

func sha256Bytes(b []byte) []byte { h := sha256.Sum256(b); return h[:] }

type readCounter struct {
	reader io.Reader
	bytes  int
	calls  int
}

func (r *readCounter) Read(b []byte) (int, error) {
	r.calls++
	n, err := r.reader.Read(b)
	r.bytes += n
	return n, err
}

func TestMigrationPreparedFileRejectsBoundsHashAndCancellationBeforePublication(t *testing.T) {
	ctx := context.Background()
	s, st := newService(t, &fakeBroker{})
	content := testContent(4096)
	for _, size := range []int64{-1, 4095, PreparedFileMaximumBytes + 1} {
		reader := &readCounter{reader: bytes.NewReader(content)}
		_, err := s.StageMigrationFile(ctx, spaceId, strings.Repeat("1", 64), strings.Repeat("2", 64), size, preparedDigest(content), reader)
		require.ErrorIs(t, err, ErrPreparedFileContent)
		require.Zero(t, reader.calls)
	}
	for _, bad := range [][]byte{content[:4095], append(bytes.Clone(content), 7), testContent(4097)[:4096]} {
		_, err := s.StageMigrationFile(ctx, spaceId, strings.Repeat("1", 64), strings.Repeat("2", 64), 4096, preparedDigest(content), bytes.NewReader(bad))
		require.ErrorIs(t, err, ErrPreparedFileContent)
	}
	canceled, cancel := context.WithCancel(ctx)
	cancel()
	reader := &readCounter{reader: bytes.NewReader(content)}
	_, err := s.StageMigrationFile(canceled, spaceId, strings.Repeat("1", 64), strings.Repeat("2", 64), 4096, preparedDigest(content), reader)
	require.ErrorIs(t, err, context.Canceled)
	require.Zero(t, reader.calls)
	info, err := st.ListSpace(ctx, spaceId)
	require.NoError(t, err)
	require.Empty(t, info)
}

func TestMigrationPreparedFileSurvivesActualStoreCloseAndReopen(t *testing.T) {
	ctx := context.Background()
	dir := t.TempDir()
	dbPath, filesPath := filepath.Join(dir, "metadata.db"), filepath.Join(dir, "files")
	db, err := anystore.Open(ctx, dbPath, nil)
	require.NoError(t, err)
	st, err := store.New(ctx, filesPath, db)
	require.NoError(t, err)
	s := New(st, nil)
	content := testContent(4096)
	prepared, err := s.StageMigrationFile(ctx, spaceId, strings.Repeat("a", 64), strings.Repeat("b", 64), 4096, preparedDigest(content), bytes.NewReader(content))
	require.NoError(t, err)
	require.NoError(t, db.Close())
	db2, err := anystore.Open(ctx, dbPath, nil)
	require.NoError(t, err)
	defer db2.Close()
	st2, err := store.New(ctx, filesPath, db2)
	require.NoError(t, err)
	s2 := New(st2, nil)
	require.NoError(t, s2.VerifyMigrationFile(ctx, spaceId, prepared))
	root, _ := cid.Decode(prepared.RootCID)
	require.ErrorIs(t, st2.Delete(ctx, spaceId, root), store.ErrPreparedPayloadPinned)
	require.NoError(t, st2.ReleasePreparedPayload(ctx, spaceId, root, prepared.IntentID, prepared.Fingerprint))
	require.NoError(t, st2.Delete(ctx, spaceId, root))
	require.Error(t, s2.VerifyMigrationFile(ctx, spaceId, prepared))
}

type preparedQueue struct {
	fail  bool
	calls int
}

func (q *preparedQueue) Enqueue(context.Context, string, string, string) error {
	q.calls++
	if q.fail {
		return errors.New("queue unavailable")
	}
	return nil
}

func TestMigrationPreparedFileKeepsPinThroughFailedAdoptionAndRetriesSameRoot(t *testing.T) {
	ctx := context.Background()
	s, st := newService(t, &fakeBroker{})
	content := testContent(16384)
	prepared, err := s.StageMigrationFile(ctx, spaceId, strings.Repeat("a", 64), strings.Repeat("b", 64), int64(len(content)), preparedDigest(content), bytes.NewReader(content))
	require.NoError(t, err)
	queue := &preparedQueue{fail: true}
	s.SetQueue(queue)
	root, _ := cid.Decode(prepared.RootCID)
	require.Error(t, s.AdoptMigrationFile(ctx, spaceId, "owner", "reserved-file-id", prepared))
	require.ErrorIs(t, st.Offload(ctx, spaceId, root), store.ErrPreparedPayloadPinned)
	queue.fail = false
	require.NoError(t, s.AdoptMigrationFile(ctx, spaceId, "owner", "reserved-file-id", prepared))
	require.NoError(t, s.AdoptMigrationFile(ctx, spaceId, "owner", "reserved-file-id", prepared))
	info, err := st.Info(ctx, spaceId, root)
	require.NoError(t, err)
	require.Equal(t, []string{"reserved-file-id"}, info.Refs)
	infos, err := st.ListSpace(ctx, spaceId)
	require.NoError(t, err)
	require.Len(t, infos, 1)
	pinned, err := st.PreparedPayloadPinned(ctx, spaceId, root)
	require.NoError(t, err)
	require.False(t, pinned)
}
