package capturecontrol

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"io"
	"os"
	"path/filepath"
)

var ErrPrivateManifest = errors.New("unchanged private native source manifest required")

const MaximumManifestBytes = 64 << 20

// ReadPrivateManifest reads only the immutable file written by the native
// capture. The caller supplies the capture's returned directory, never a member
// path from transported JSON. It does not grant source or destination authority.
func ReadPrivateManifest(directory string) ([]byte, string, error) {
	if !filepath.IsAbs(directory) || filepath.Clean(directory) != directory {
		return nil, "", ErrPrivateManifest
	}
	canonical, err := filepath.EvalSymlinks(directory)
	if err != nil || canonical != directory {
		return nil, "", errors.Join(ErrPrivateManifest, err)
	}
	info, err := os.Lstat(directory)
	if err != nil || !info.IsDir() || info.Mode().Perm() != 0700 {
		return nil, "", errors.Join(ErrPrivateManifest, err)
	}
	path := filepath.Join(directory, "manifest.json")
	before, err := os.Lstat(path)
	if err != nil || !before.Mode().IsRegular() || before.Mode().Perm() != 0400 ||
		before.Size() < 1 || before.Size() > MaximumManifestBytes {
		return nil, "", errors.Join(ErrPrivateManifest, err)
	}
	file, err := os.Open(path)
	if err != nil {
		return nil, "", errors.Join(ErrPrivateManifest, err)
	}
	opened, statErr := file.Stat()
	if statErr != nil || !os.SameFile(before, opened) {
		_ = file.Close()
		return nil, "", errors.Join(ErrPrivateManifest, statErr)
	}
	raw, readErr := io.ReadAll(io.LimitReader(file, MaximumManifestBytes+1))
	after, afterErr := file.Stat()
	closeErr := file.Close()
	current, currentErr := os.Lstat(path)
	if readErr != nil || afterErr != nil || closeErr != nil || currentErr != nil ||
		int64(len(raw)) != before.Size() || len(raw) > MaximumManifestBytes ||
		!os.SameFile(before, after) || !os.SameFile(before, current) ||
		before.Size() != after.Size() || before.Mode() != after.Mode() ||
		!before.ModTime().Equal(after.ModTime()) || !current.Mode().IsRegular() ||
		current.Mode().Perm() != 0400 {
		return nil, "", errors.Join(ErrPrivateManifest, readErr, afterErr, closeErr, currentErr)
	}
	digest := sha256.Sum256(raw)
	return raw, hex.EncodeToString(digest[:]), nil
}
