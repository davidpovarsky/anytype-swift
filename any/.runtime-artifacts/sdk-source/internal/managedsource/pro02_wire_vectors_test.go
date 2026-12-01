package managedsource

import (
	"encoding/json"
	"os"
	"testing"
)

func TestEmitOriginalSourceWireVectors(t *testing.T) {
	if os.Getenv("PRO02_SOURCE_WIRE_OUTPUT") == "" {
		t.Skip("explicit original wire-vector producer only")
	}
	key := Key{ProviderID: "apple-notes", WorkspaceID: "shared-workspace", SourceNamespace: "original-account", SourceID: "note/נִקּוּד e\u0301"}
	identity, err := NewIdentity("synthetic-account", "synthetic-network", "synthetic-space", key)
	if err != nil {
		t.Fatal(err)
	}
	root, err := NativeRoot(identity)
	if err != nil {
		t.Fatal(err)
	}
	base := Input{Source: key, OperationID: "original-batch/opaque-id", PayloadHash: Hash("entire original batch"), SourceHash: Hash("original source bytes"),
		Title: "כותרת <>&\u2028", Paragraph: "\u0001\nנִקּוּד e\u0301 😀"}
	var vectors []map[string]any
	for _, name := range []string{"initial", "previous", "different-normalization"} {
		in := base
		current := identity
		if name == "previous" {
			in.Previous = &Reference{LogicalID: identity.LogicalID, ObjectID: root.Id, ProjectionID: identity.ProjectionID, Revision: Hash("native frontier")}
		}
		if name == "different-normalization" {
			in.Source.SourceID = "note/נִקּוּד é"
			current, err = NewIdentity("synthetic-account", "synthetic-network", "synthetic-space", in.Source)
			if err != nil {
				t.Fatal(err)
			}
		}
		binding, err := NewBinding(current, in)
		if err != nil {
			t.Fatal(err)
		}
		raw, err := json.Marshal(in)
		if err != nil {
			t.Fatal(err)
		}
		vectors = append(vectors, map[string]any{"name": name, "identity": current, "input": in, "inputWire": string(raw), "fingerprint": binding.Fingerprint, "contentFingerprint": binding.ContentFingerprint})
	}
	raw, err := json.MarshalIndent(vectors, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if err = os.WriteFile(os.Getenv("PRO02_SOURCE_WIRE_OUTPUT"), raw, 0600); err != nil {
		t.Fatal(err)
	}
	t.Log("Produced protocol vectors from unchanged original managedsource/contract.go; this is not a runtime acceptance test")
}
