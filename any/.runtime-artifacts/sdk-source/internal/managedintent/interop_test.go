package managedintent

import "testing"

// Shared byte vectors with the Swift v2 owner. Canonically equivalent Unicode
// strings deliberately remain different native inputs; JSON/NFC must not choose
// this contract's fingerprint.
func TestManagedCreationSwiftFingerprintVectors(t *testing.T) {
	for _, test := range []struct{ body, want string }{
		{"e\u0301 שלום 🧪", "99e3c0bc27649ccd890d2bf1c287bb22270f88368bde3b7b152cf97df639a13c"},
		{"é שלום 🧪", "636e7e90c7897a5ce2f2f518821e2a4444863e839382d926a294f886b31e2874"},
	} {
		binding, err := NewBinding("account", "space", Input{LogicalID: "78b321d1-95f0-43ae-86e1-4ebd9d01df06", Title: "Title", InitialParagraph: test.body})
		if err != nil {
			t.Fatal(err)
		}
		if binding.Fingerprint != test.want {
			t.Fatalf("native/Swift byte contract mismatch: got %s", binding.Fingerprint)
		}
	}
}
