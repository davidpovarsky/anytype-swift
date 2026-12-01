package spaceimpl

import (
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/spaceobjects"
	"github.com/anyproto/any-sync-sdk/space"
)

func TestManagedDocumentCreationPolicy(t *testing.T) {
	ordinary, err := managedDocumentCreateOpts(space.CreateObjectOpts{Type: "page"})
	if err != nil || ordinary.Unencrypted || ordinary.ChangeType != objectChangeType {
		t.Fatalf("ordinary root changed: %+v, %v", ordinary, err)
	}
	good, err := managedDocumentCreateOpts(space.CreateObjectOpts{Type: "page", ManagedPlaintext: true, InitialProperties: map[string]map[string]any{"any": {"name": "synthetic"}}})
	if err != nil || !good.Unencrypted || good.ChangeType != spaceobjects.ManagedDocumentChangeType {
		t.Fatalf("managed root missing: %+v, %v", good, err)
	}
	for _, opts := range []space.CreateObjectOpts{
		{Type: "other", ManagedPlaintext: true},
		{Type: "page", ManagedPlaintext: true, From: "existing-private"},
		{Type: "page", ManagedPlaintext: true, Collections: []string{"private"}},
		{Type: "page", ManagedPlaintext: true, InitialProperties: map[string]map[string]any{"any": {"description": "private"}}},
	} {
		if _, err := managedDocumentCreateOpts(opts); err == nil {
			t.Fatalf("unexpected allowed bootstrap: %+v", opts)
		}
	}
}
