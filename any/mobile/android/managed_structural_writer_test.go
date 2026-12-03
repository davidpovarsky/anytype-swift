//go:build gomobile

package mobile

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/embedded"
)

func TestBoundManagedPoliciesPreserveLegacyABIAndRejectUnknownExperiment(t *testing.T) {
	root := filepath.Join(t.TempDir(), "uncreated-root")
	nodeconf := string(config.NodeconfPlaceholder())
	if nodeconf == "" {
		t.Fatal("original local-only nodeconf fixture is required")
	}
	// These exact old call signatures still compile, and disabled ninth input
	// preserves the same original managed/control-token refusal and result shape.
	results := []*BoundStartResult{
		StartBoundWithResult(root, "127.0.0.1:0", nodeconf, "", "", "managed", ""),
		StartBoundWithManagedReadPolicy(root, "127.0.0.1:0", nodeconf, "", "", "managed", "", ""),
		StartBoundWithManagedPolicies(root, "127.0.0.1:0", nodeconf, "", "", "managed", "", "", ""),
	}
	for _, result := range results {
		if result == nil || result.Code != embedded.Code(embedded.ErrBadOptions) || result.Address != "" || result.NetworkID != "" {
			t.Fatalf("old disabled start did not preserve its original refusal: %#v", result)
		}
		if result.Message != results[0].Message {
			t.Fatal("disabled start changed the original refusal")
		}
	}
	for _, selection := range []string{"unknown-experiment", " " + config.ManagedExperimentalStructuralWriterV1} {
		result := StartBoundWithManagedPolicies(root, "127.0.0.1:0", nodeconf, "", "", "managed", "test-owned-control", "", selection)
		if result == nil || result.Code != embedded.Code(embedded.ErrBadOptions) || result.Address != "" || result.NetworkID != "" {
			t.Fatalf("explicit ninth input was dropped or normalized: %#v", result)
		}
	}
	if _, err := os.Stat(root); !os.IsNotExist(err) {
		t.Fatalf("refused start created data: %v", err)
	}
	if embedded.Address() != "" {
		t.Fatal("refused start retained a listener")
	}
}
