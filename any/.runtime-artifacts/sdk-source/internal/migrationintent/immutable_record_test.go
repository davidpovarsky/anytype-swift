package migrationintent

import (
	"bytes"
	"context"
	"errors"
	"path/filepath"
	"strings"
	"testing"
)

func TestImmutableRecordIntentRestartAndCrossRouteCollision(t *testing.T) {
	ctx := context.Background()
	path := filepath.Join(t.TempDir(), "projection.db")
	db, journal := openTestStore(t, path)
	entry := entryFor(t, journal, "first signed native immutable record")
	entry.Kind, entry.Stage = ImmutableRecord, ImmutableRecordStage
	entry.ObjectID, entry.ChangeID = "native-object", "native-record-change"
	entry.Spec = []byte(`{"objectId":"native-object","dataset":"owner_provenance","values":{"source":"original"}}`)
	entry.Fingerprint, _ = journal.Fingerprint(entry.Binding, entry.Kind, entry.Spec, entry.SourceSpec)
	first, err := journal.Reserve(ctx, entry)
	if err != nil {
		t.Fatal(err)
	}
	if err = db.Close(); err != nil {
		t.Fatal(err)
	}
	db, reopened := openTestStore(t, path)
	defer db.Close()
	got, err := reopened.Load(ctx, entry.Binding.IntentID, ImmutableRecordStage)
	if err != nil || !bytes.Equal(first.Raw, got.Raw) || first.Fingerprint != got.Fingerprint {
		t.Fatalf("exact record reservation did not survive restart: %v", err)
	}
	for _, mode := range []string{"root", "block", "alternate-intent"} {
		wrong := *entry
		wrong.Raw = []byte("replacement forbidden")
		switch mode {
		case "root":
			wrong.Kind, wrong.Stage = "object", "root"
			wrong.ChangeID = wrong.ObjectID
		case "block":
			wrong.Kind, wrong.Stage = "editorBlock", "block"
		case "alternate-intent":
			wrong.Binding.IntentID = strings.Repeat("d", 64)
		}
		wrong.Fingerprint, _ = reopened.Fingerprint(wrong.Binding, wrong.Kind, wrong.Spec, wrong.SourceSpec)
		if _, err := reopened.Reserve(ctx, &wrong); !errors.Is(err, ErrCollision) {
			t.Fatalf("%s did not refuse cross-route/alternate identity: %v", mode, err)
		}
	}
	bad := *entry
	bad.Stage = "block"
	if _, err := reopened.Reserve(ctx, &bad); !errors.Is(err, ErrCorrupt) {
		t.Fatalf("immutable kind reused editor stage: %v", err)
	}
	if _, err := reopened.Load(ctx, entry.Binding.IntentID, "block"); !errors.Is(err, ErrNotFound) {
		t.Fatalf("legacy route acquired an immutable preparation: %v", err)
	}
}
