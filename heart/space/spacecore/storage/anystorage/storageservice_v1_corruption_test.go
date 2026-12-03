package anystorage

import (
	"context"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/go-sqlite"
	"github.com/stretchr/testify/require"
)

// The space store still uses the original v1 SQLite driver. Its private error
// type cannot be decoded by the separate zombiezen driver used by the v2 index.
func TestProvenUnusableV1SQLiteErrors(t *testing.T) {
	canceled, cancel := context.WithCancel(context.Background())
	cancel()
	expired, expire := context.WithDeadline(context.Background(), time.Unix(0, 0))
	defer expire()
	for _, tc := range []struct {
		name string
		ctx  context.Context
		err  error
		want bool
	}{
		{"corrupt", context.Background(), sqlite.ResultCorrupt.ToError(), true},
		{"not-a-database", context.Background(), sqlite.ResultNotADB.ToError(), true},
		{"extended-corrupt", context.Background(), sqlite.ResultCorruptVTab.ToError(), true},
		{"cannot-open", context.Background(), sqlite.ResultCantOpen.ToError(), false},
		{"busy", context.Background(), sqlite.ResultBusy.ToError(), false},
		{"locked", context.Background(), sqlite.ResultLocked.ToError(), false},
		{"read-only", context.Background(), sqlite.ResultReadOnly.ToError(), false},
		{"io-error", context.Background(), sqlite.ResultIOErr.ToError(), false},
		{"interrupted", context.Background(), sqlite.ResultInterrupt.ToError(), false},
		{"cancellation-in-error-chain", context.Background(), errors.Join(sqlite.ResultCorrupt.ToError(), context.Canceled), false},
		{"deadline-in-error-chain", context.Background(), errors.Join(sqlite.ResultNotADB.ToError(), context.DeadlineExceeded), false},
		{"canceled-caller", canceled, sqlite.ResultCorrupt.ToError(), false},
		{"expired-caller", expired, sqlite.ResultNotADB.ToError(), false},
		{"untyped-open-error", context.Background(), errors.New("file is not a database"), false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			reason, proven := provenUnusable(tc.ctx, fmt.Errorf("original store open: %w", tc.err), filepath.Join(t.TempDir(), "store.db"))
			require.Equal(t, tc.want, proven)
			if tc.want {
				require.Equal(t, "DB_CORRUPTION", reason)
			} else {
				require.Empty(t, reason)
			}
		})
	}
}

// Exercise actual any-store v1, filesystem rename, and byte/identity retention.
// This is a corrupt-file preservation boundary, not valid WAL recovery.
func TestV1CorruptOpenPreservesOriginal(t *testing.T) {
	s := newTestService(t)
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	const spaceID = "corrupt-original-space"
	dir := filepath.Join(s.rootPath, spaceID)
	require.NoError(t, os.MkdirAll(dir, 0700))
	dbPath := filepath.Join(dir, "store.db")
	require.NoError(t, os.WriteFile(dbPath, []byte(strings.Repeat("synthetic non-SQLite page\n", 64)), 0600))
	before := observeOrphanWalFile(t, dbPath)

	db, err := s.openDb(ctx, spaceID)
	if db != nil {
		t.Cleanup(func() { require.NoError(t, db.Close()) })
	}
	require.ErrorIs(t, err, spacestorage.ErrSpaceStorageMissing)
	require.Nil(t, db)
	backups := s.ListCorruptedBackups()
	require.Len(t, backups, 1)
	require.Equal(t, spaceID, backups[0].SpaceId)
	requireOrphanWalFileKept(t, filepath.Join(backups[0].BackupPath, "store.db"), before)
	_, statErr := os.Stat(dbPath)
	require.ErrorIs(t, statErr, os.ErrNotExist)
}
