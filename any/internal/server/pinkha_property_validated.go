package server

import (
	"context"
	"github.com/anyproto/any-sync-sdk/space"
)

// This error contains only the existing descriptor policy's field/format
// metadata. It never retains a supplied property value or document content.
type pinkhaPropertyDescriptorError struct{ violation *descriptorViolation }

func (e *pinkhaPropertyDescriptorError) Error() string {
	return "property value does not fit its current locked descriptor"
}

func pinkhaValidatePropertyDescriptors(defs []space.PropertyDef, patch map[string]any) error {
	if violation := validateDescriptorValues(defs, patch); violation != nil {
		return &pinkhaPropertyDescriptorError{violation: violation}
	}
	return nil
}

func pinkhaSetPropertiesValidated(ctx context.Context, sp space.Space,
	objectID, ownerID string, patch map[string]any, sequence uint64) (space.ModifyResult, error) {
	// The SDK loads dependencies before entering its ordered tree locks, then
	// supplies current property definitions under the same lock set that
	// protects membership, target versions and the final signed append.
	// This callback performs no HTTP lookup, tree load or schema mutation.
	var requirements []space.TypeDatasetRequirement
	if ownerID == "any" {
		if _, changingType := patch["type"]; changingType {
			requirements = []space.TypeDatasetRequirement{{Module: "editor", Dataset: "editor_blocks", Canonical: true}}
		}
	}
	return space.SetConditionalValidated(ctx, sp, objectID, ownerID, patch, sequence,
		func(defs []space.PropertyDef) error {
			if violation := validatePinkhaPresentationPatch(ownerID, patch); violation != nil {
				return &pinkhaPropertyDescriptorError{violation: violation}
			}
			return pinkhaValidatePropertyDescriptors(defs, patch)
		}, requirements...)
}
