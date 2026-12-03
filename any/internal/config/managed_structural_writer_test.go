package config

import (
	"reflect"
	"strings"
	"testing"
)

func TestManagedExperimentalStructuralWriterPolicyClosedManagedIntake(t *testing.T) {
	for _, tc := range []struct {
		name, policy, mode, token string
		allowed                   bool
	}{
		{"disabled-default", "", "", "", true},
		{"disabled-managed", "", ModeManaged, "", true},
		{"disabled-standalone", "", ModeStandalone, "", true},
		{"explicit-managed", ManagedExperimentalStructuralWriterV1, ModeManaged, "test-owned-control", true},
		{"not-managed", ManagedExperimentalStructuralWriterV1, ModeStandalone, "test-owned-control", false},
		{"implicit-mode", ManagedExperimentalStructuralWriterV1, "", "test-owned-control", false},
		{"invalid-mode", ManagedExperimentalStructuralWriterV1, "unsupported", "test-owned-control", false},
		{"minted-token-forbidden", ManagedExperimentalStructuralWriterV1, ModeManaged, "", false},
		{"blank-token", ManagedExperimentalStructuralWriterV1, ModeManaged, " \n\t", false},
		{"no-trim", " " + ManagedExperimentalStructuralWriterV1, ModeManaged, "test-owned-control", false},
		{"no-case-fold", strings.ToUpper(ManagedExperimentalStructuralWriterV1), ModeManaged, "test-owned-control", false},
		{"no-future-version", "pinkha-managed-experimental-structural-writer-v2", ModeManaged, "test-owned-control", false},
		{"no-trailing-data", ManagedExperimentalStructuralWriterV1 + "\x00", ModeManaged, "test-owned-control", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			err := ValidateManagedStructuralWriterPolicy(tc.policy, tc.mode, tc.token)
			if (err == nil) != tc.allowed {
				t.Fatalf("allowed=%v error=%v", tc.allowed, err)
			}
			if err != nil && strings.Contains(err.Error(), "test-owned-control") {
				t.Fatal("policy error exposed the managed control token")
			}
		})
	}
	if Defaults().ManagedStructuralWriterPolicy != "" {
		t.Fatal("default configuration enabled experimental writer admission")
	}
	field, ok := reflect.TypeOf(Config{}).FieldByName("ManagedStructuralWriterPolicy")
	if !ok || field.Tag.Get("yaml") != "-" {
		t.Fatal("the host-only selection must not become a persisted config setting")
	}
}
