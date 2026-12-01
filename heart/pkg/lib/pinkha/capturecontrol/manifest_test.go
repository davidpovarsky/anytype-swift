package capturecontrol

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"os"
	"path/filepath"
	"testing"
)

func privateFixture(t *testing.T) (string, []byte) {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	if err := os.Chmod(root, 0700); err != nil {
		t.Fatal(err)
	}
	data := []byte("{\"Contract\":\"actual native test fixture\"}\n")
	if err := os.WriteFile(filepath.Join(root, "manifest.json"), data, 0400); err != nil {
		t.Fatal(err)
	}
	return root, data
}

func TestExactImmutableManifestRead(t *testing.T) {
	root, original := privateFixture(t)
	raw, digest, err := ReadPrivateManifest(root)
	if err != nil {
		t.Fatal(err)
	}
	expected := sha256.Sum256(original)
	if string(raw) != string(original) || digest != hex.EncodeToString(expected[:]) {
		t.Fatal("native bytes changed")
	}
}

func TestWritableSymlinkNonPrivateAndOversizedManifestRefused(t *testing.T) {
	t.Run("writable", func(t *testing.T) {
		root, _ := privateFixture(t)
		if err := os.Chmod(filepath.Join(root, "manifest.json"), 0600); err != nil {
			t.Fatal(err)
		}
		if _, _, err := ReadPrivateManifest(root); !errors.Is(err, ErrPrivateManifest) {
			t.Fatal(err)
		}
	})
	t.Run("directory permissions", func(t *testing.T) {
		root, _ := privateFixture(t)
		if err := os.Chmod(root, 0755); err != nil {
			t.Fatal(err)
		}
		if _, _, err := ReadPrivateManifest(root); !errors.Is(err, ErrPrivateManifest) {
			t.Fatal(err)
		}
	})
	t.Run("file symlink", func(t *testing.T) {
		root, _ := privateFixture(t)
		path := filepath.Join(root, "manifest.json")
		if err := os.Rename(path, path+".original"); err != nil {
			t.Fatal(err)
		}
		if err := os.Symlink(path+".original", path); err != nil {
			t.Fatal(err)
		}
		if _, _, err := ReadPrivateManifest(root); !errors.Is(err, ErrPrivateManifest) {
			t.Fatal(err)
		}
	})
	t.Run("directory symlink", func(t *testing.T) {
		root, _ := privateFixture(t)
		link := filepath.Join(t.TempDir(), "linked")
		if err := os.Symlink(root, link); err != nil {
			t.Fatal(err)
		}
		if _, _, err := ReadPrivateManifest(link); !errors.Is(err, ErrPrivateManifest) {
			t.Fatal(err)
		}
	})
	t.Run("size before reading", func(t *testing.T) {
		root, _ := privateFixture(t)
		path := filepath.Join(root, "manifest.json")
		if err := os.Chmod(path, 0600); err != nil {
			t.Fatal(err)
		}
		if err := os.Truncate(path, MaximumManifestBytes+1); err != nil {
			t.Fatal(err)
		}
		if err := os.Chmod(path, 0400); err != nil {
			t.Fatal(err)
		}
		if _, _, err := ReadPrivateManifest(root); !errors.Is(err, ErrPrivateManifest) {
			t.Fatal(err)
		}
	})
}
