package spaceobjects

import "testing"

func TestManagedDocumentPlaintextRegistration(t *testing.T) {
	spec, ok := plaintextSpecs[ManagedDocumentChangeType]
	if !ok || len(spec.Datasets) != 2 {
		t.Fatal("managed class must have exactly two permitted datasets")
	}
	for _, dataset := range []string{"objects", "editor_blocks"} {
		if _, ok := spec.Datasets[dataset]; !ok {
			t.Fatalf("missing dataset %s", dataset)
		}
	}
	if _, ok := plaintextSpecs["object"]; ok {
		t.Fatal("ordinary objects became plaintext")
	}
	if validateEncryptionClass("object", false) != nil || validateEncryptionClass("object", true) == nil {
		t.Fatal("ordinary encryption policy changed")
	}
	if validateEncryptionClass(ManagedDocumentChangeType, true) != nil || validateEncryptionClass(ManagedDocumentChangeType, false) == nil {
		t.Fatal("managed encryption flag mismatch")
	}
}
