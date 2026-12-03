package config

import (
	"fmt"
	"strings"
)

// ManagedExperimentalStructuralWriterV1 is a closed managed-host experiment
// selection, not a signature, completed qualification or a writer permission.
// Empty is disabled. Original managed root, current account/run/ACL, consent,
// native capture/replay and source/future-history checks remain authoritative.
const ManagedExperimentalStructuralWriterV1 = "pinkha-managed-experimental-structural-writer-v1"

// ValidateManagedStructuralWriterPolicy is shared by embedded and direct server
// intake. The accepted nonempty selection requires an existing explicit managed
// control token before directory creation, reservation, token minting or listen.
// No trimming, case folding, future-version fallback or input/token echoing.
func ValidateManagedStructuralWriterPolicy(policy, mode, controlToken string) error {
	if policy == "" {
		return nil
	}
	if policy != ManagedExperimentalStructuralWriterV1 {
		return fmt.Errorf("managedStructuralWriterPolicy: unsupported policy")
	}
	parsed, err := ParseMode(mode)
	if err != nil || parsed != ModeManaged {
		return fmt.Errorf("managedStructuralWriterPolicy: managed mode required")
	}
	if strings.TrimSpace(controlToken) == "" {
		return fmt.Errorf("managedStructuralWriterPolicy: explicit managed control token required")
	}
	return nil
}
