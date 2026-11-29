package anystorage

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/stretchr/testify/require"
)

type orphanWalFileWitness struct {
	body []byte
	info os.FileInfo
}

func observeOrphanWalFile(t *testing.T, name string) orphanWalFileWitness {
	t.Helper()
	body, err := os.ReadFile(name)
	require.NoError(t, err)
	info, err := os.Stat(name)
	require.NoError(t, err)
	require.True(t, info.Mode().IsRegular())
	return orphanWalFileWitness{body: body, info: info}
}

func requireOrphanWalFileKept(t *testing.T, name string, before orphanWalFileWitness) {
	t.Helper()
	after := observeOrphanWalFile(t, name)
	require.True(t, os.SameFile(before.info, after.info), "the original file must remain")
	require.Equal(t, before.info.Mode(), after.info.Mode())
	require.Equal(t, before.info.ModTime(), after.info.ModTime())
	require.Equal(t, before.body, after.body, "preservation failure must not change the original bytes")
}

func requireSelfDescendantRenameFailure(t *testing.T, err error, root string) {
	t.Helper()
	require.Error(t, err)
	require.False(t, errors.Is(err, spacestorage.ErrSpaceStorageMissing),
		"a failed preservation is not safe missing storage")
	var renameErr *os.LinkError
	require.True(t, errors.As(err, &renameErr), "the real os.Rename error must propagate")
	require.Equal(t, "rename", renameErr.Op)
	require.Equal(t, filepath.Clean(root), renameErr.Old)
	require.Equal(t, filepath.Clean(root), filepath.Dir(renameErr.New))
	require.True(t, strings.HasPrefix(filepath.Base(renameErr.New), "."+backupSuffix))
}

// "." makes the real backup path a descendant of its source directory. That
// rename must fail even when the tests run as root: it needs no permission
// assumption, clock race, fake storage implementation, or injected rename.
// These are direct tests of both production callers of preserveOrphanWal.
func TestOrphanWalPreservationFailure(t *testing.T) {
	for _, caller := range []string{"open", "create"} {
		t.Run(caller, func(t *testing.T) {
			s := newTestService(t)
			ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
			defer cancel()
			dbPath := filepath.Join(s.rootPath, "store.db")
			require.NoError(t, os.WriteFile(dbPath, nil, 0600))
			require.NoError(t, os.WriteFile(dbPath+"-wal", []byte("synthetic orphan WAL bytes that must survive"), 0600))
			mainBefore := observeOrphanWalFile(t, dbPath)
			walBefore := observeOrphanWalFile(t, dbPath+"-wal")
			rootBefore, err := os.Stat(s.rootPath)
			require.NoError(t, err)

			var db anystore.DB
			switch caller {
			case "open":
				db, err = s.openDb(ctx, ".")
			case "create":
				db, err = s.createDb(ctx, ".")
			default:
				t.Fatalf("unknown caller %q", caller)
			}
			if db != nil {
				t.Cleanup(func() { require.NoError(t, db.Close()) })
			}
			require.ErrorIs(t, err, errOrphanWalPreservation)
			requireSelfDescendantRenameFailure(t, err, s.rootPath)
			require.Nil(t, db, "anystore.Open must not follow a failed WAL preservation")
			requireOrphanWalFileKept(t, dbPath, mainBefore)
			requireOrphanWalFileKept(t, dbPath+"-wal", walBefore)
			rootAfter, statErr := os.Stat(s.rootPath)
			require.NoError(t, statErr)
			require.True(t, os.SameFile(rootBefore, rootAfter))
			require.Empty(t, s.ListCorruptedBackups())
			entries, readErr := os.ReadDir(s.rootPath)
			require.NoError(t, readErr)
			names := make([]string, 0, len(entries))
			for _, entry := range entries {
				names = append(names, entry.Name())
			}
			require.Equal(t, []string{"store.db", "store.db-wal"}, names,
				"failure must not create a replacement database or side files")
		})
	}
}

// A self-referential symlink supplies a real, deterministic non-ENOENT Stat
// failure on the selected Linux/Darwin filesystem route. It is a test-owned
// path, not an account, and the production service must leave it untouched.
func TestOrphanWalInspectionFailure(t *testing.T) {
	for _, leaf := range []string{"store.db", "store.db-wal"} {
		t.Run(leaf, func(t *testing.T) {
			s := newTestService(t)
			const spaceID = "space1"
			dir := filepath.Join(s.rootPath, spaceID)
			require.NoError(t, os.MkdirAll(dir, 0700))
			dbPath := filepath.Join(dir, "store.db")
			require.NoError(t, os.WriteFile(dbPath, nil, 0600))
			require.NoError(t, os.WriteFile(dbPath+"-wal", []byte("synthetic untouched WAL"), 0600))
			failedPath := filepath.Join(dir, leaf)
			require.NoError(t, os.Remove(failedPath))
			require.NoError(t, os.Symlink(leaf, failedPath))
			linkBefore, err := os.Lstat(failedPath)
			require.NoError(t, err)
			otherPath := dbPath
			if leaf == "store.db" {
				otherPath = dbPath + "-wal"
			}
			otherBefore := observeOrphanWalFile(t, otherPath)
			_, probeErr := os.Stat(failedPath)
			require.Error(t, probeErr)
			require.False(t, errors.Is(probeErr, os.ErrNotExist),
				"the setup must reach a genuine inspection failure, not absence")
			var probePathErr *os.PathError
			require.True(t, errors.As(probeErr, &probePathErr))

			preserved, err := s.preserveOrphanWal(spaceID, dbPath)
			require.False(t, preserved)
			require.ErrorIs(t, err, errOrphanWalPreservation)
			require.ErrorIs(t, err, probePathErr.Err)
			var pathErr *os.PathError
			require.True(t, errors.As(err, &pathErr))
			require.Equal(t, "stat", pathErr.Op)
			require.Equal(t, failedPath, pathErr.Path)
			linkAfter, statErr := os.Lstat(failedPath)
			require.NoError(t, statErr)
			require.True(t, os.SameFile(linkBefore, linkAfter))
			target, readErr := os.Readlink(failedPath)
			require.NoError(t, readErr)
			require.Equal(t, leaf, target)
			requireOrphanWalFileKept(t, otherPath, otherBefore)
			require.Empty(t, s.ListCorruptedBackups())
		})
	}
}

// Later recovery branches also must not report safe missing storage when the
// real preservation rename fails. Unlike the pre-open WAL case, an ordinary
// database open/close may update its durability bookkeeping; that case asserts
// retained identity and usable original storage, not invented byte equality.
func TestFailedRecoveryBackupIsNotMissing(t *testing.T) {
	t.Run("corrupt-open", func(t *testing.T) {
		s := newTestService(t)
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		dbPath := filepath.Join(s.rootPath, "store.db")
		require.NoError(t, os.WriteFile(dbPath, []byte(strings.Repeat("synthetic non-SQLite page\n", 64)), 0600))
		before := observeOrphanWalFile(t, dbPath)

		db, err := s.openDb(ctx, ".")
		if db != nil {
			t.Cleanup(func() { require.NoError(t, db.Close()) })
		}
		require.ErrorContains(t, err, "backup corrupted space store:")
		requireSelfDescendantRenameFailure(t, err, s.rootPath)
		require.Nil(t, db)
		requireOrphanWalFileKept(t, dbPath, before)
		require.Empty(t, s.ListCorruptedBackups())
	})

	t.Run("uninitialized-storage", func(t *testing.T) {
		s := newTestService(t)
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		makeUninitializedStore(t, s, ".")
		dbPath := filepath.Join(s.rootPath, "store.db")
		before, err := os.Stat(dbPath)
		require.NoError(t, err)
		require.True(t, before.Size() > 0)

		st, err := s.WaitSpaceStorage(ctx, ".")
		if st != nil {
			t.Cleanup(func() { require.NoError(t, st.Close(context.Background())) })
		}
		require.ErrorContains(t, err, "backup uninitialized space store:")
		requireSelfDescendantRenameFailure(t, err, s.rootPath)
		require.Nil(t, st)
		after, statErr := os.Stat(dbPath)
		require.NoError(t, statErr)
		require.True(t, os.SameFile(before, after), "the original database must not be replaced")
		require.True(t, after.Size() > 0)
		require.Empty(t, s.ListCorruptedBackups())

		// The real any-store database remains openable and still lacks the
		// space collections; failure has not installed a replacement space.
		db, openErr := anystore.Open(ctx, dbPath, s.anyStoreConfig())
		require.NoError(t, openErr)
		defer func() { require.NoError(t, db.Close()) }()
		_, buildErr := spacestorage.New(ctx, ".", db)
		require.ErrorIs(t, buildErr, anystore.ErrCollectionNotFound)
	})
}

func TestOrphanWalMissingMain(t *testing.T) {
	t.Run("create-preserves-nonempty-wal", func(t *testing.T) {
		s := newTestService(t)
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		payload := newCreatePayload(t)
		spaceID := payload.SpaceHeaderWithId.Id
		dir := filepath.Join(s.rootPath, spaceID)
		require.NoError(t, os.MkdirAll(dir, 0700))
		dbPath := filepath.Join(dir, "store.db")
		require.NoError(t, os.WriteFile(dbPath+"-wal", []byte("synthetic WAL with no main file"), 0600))
		walBefore := observeOrphanWalFile(t, dbPath+"-wal")
		_, statErr := os.Stat(dbPath)
		require.ErrorIs(t, statErr, os.ErrNotExist)

		st, err := s.CreateSpaceStorage(ctx, payload)
		require.NoError(t, err)
		require.NoError(t, st.Close(ctx))
		backups := s.ListCorruptedBackups()
		require.Len(t, backups, 1)
		require.Equal(t, spaceID, backups[0].SpaceId)
		requireOrphanWalFileKept(t, filepath.Join(backups[0].BackupPath, "store.db-wal"), walBefore)
		_, backupMainErr := os.Stat(filepath.Join(backups[0].BackupPath, "store.db"))
		require.ErrorIs(t, backupMainErr, os.ErrNotExist,
			"the backup must retain the original WAL-only state")
		created, statErr := os.Stat(dbPath)
		require.NoError(t, statErr)
		require.True(t, created.Size() > 0)
		reopened, err := s.WaitSpaceStorage(ctx, spaceID)
		require.NoError(t, err)
		require.NoError(t, reopened.Close(ctx))
		require.Len(t, s.ListCorruptedBackups(), 1)
	})

	t.Run("create-refuses-failed-backup", func(t *testing.T) {
		s := newTestService(t)
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		dbPath := filepath.Join(s.rootPath, "store.db")
		require.NoError(t, os.WriteFile(dbPath+"-wal", []byte("synthetic WAL that must remain without a main"), 0600))
		walBefore := observeOrphanWalFile(t, dbPath+"-wal")
		_, statErr := os.Stat(dbPath)
		require.ErrorIs(t, statErr, os.ErrNotExist)

		db, err := s.createDb(ctx, ".")
		if db != nil {
			t.Cleanup(func() { require.NoError(t, db.Close()) })
		}
		require.ErrorIs(t, err, errOrphanWalPreservation)
		requireSelfDescendantRenameFailure(t, err, s.rootPath)
		require.Nil(t, db)
		_, statErr = os.Stat(dbPath)
		require.ErrorIs(t, statErr, os.ErrNotExist,
			"failed preservation must not create the missing main file")
		requireOrphanWalFileKept(t, dbPath+"-wal", walBefore)
		require.Empty(t, s.ListCorruptedBackups())
		entries, readErr := os.ReadDir(s.rootPath)
		require.NoError(t, readErr)
		require.Len(t, entries, 1)
		require.Equal(t, "store.db-wal", entries[0].Name())
	})

	t.Run("create-with-empty-wal", func(t *testing.T) {
		s := newTestService(t)
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		payload := newCreatePayload(t)
		spaceID := payload.SpaceHeaderWithId.Id
		dir := filepath.Join(s.rootPath, spaceID)
		require.NoError(t, os.MkdirAll(dir, 0700))
		dbPath := filepath.Join(dir, "store.db")
		require.NoError(t, os.WriteFile(dbPath+"-wal", nil, 0600))
		_, statErr := os.Stat(dbPath)
		require.ErrorIs(t, statErr, os.ErrNotExist)

		st, err := s.CreateSpaceStorage(ctx, payload)
		require.NoError(t, err)
		require.NoError(t, st.Close(ctx))
		require.Empty(t, s.ListCorruptedBackups(),
			"an empty WAL must not turn ordinary creation into recovery")
		reopened, err := s.WaitSpaceStorage(ctx, spaceID)
		require.NoError(t, err)
		require.NoError(t, reopened.Close(ctx))
		require.Empty(t, s.ListCorruptedBackups())
	})
}
