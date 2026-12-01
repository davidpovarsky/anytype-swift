package space

import (
	"context"
	"errors"
)

// ErrManagedDocumentEditorModeUnavailable never means that legacy editing is
// safe. The caller must keep its draft and wait for a verified native result.
var ErrManagedDocumentEditorModeUnavailable = errors.New("managed document editor mode is unavailable")

// ManagedDocumentEditorModeService is an optional native observation service.
// It neither activates an editor epoch nor grants a write lease. Every write
// still needs its original signed native commit guard.
type ManagedDocumentEditorModeService interface {
	ObserveManagedDocumentEditorMode(context.Context, string) (ManagedDocumentEditorModeObservation, error)
}

// ObserveManagedDocumentEditorMode keeps identity admission separate from
// editor-mode observation. Original class-only managed roots can be observed;
// that does not assign them a creation-v2 logical identity.
func ObserveManagedDocumentEditorMode(ctx context.Context, sp Space, objectID string) (ManagedDocumentEditorModeObservation, error) {
	var zero ManagedDocumentEditorModeObservation
	if err := ctx.Err(); err != nil {
		return zero, err
	}
	if sp == nil || objectID == "" {
		return zero, ErrManagedDocumentEditorModeUnavailable
	}
	service, ok := sp.Objects().(ManagedDocumentEditorModeService)
	if !ok {
		return zero, ErrManagedDocumentEditorModeUnavailable
	}
	value, err := service.ObserveManagedDocumentEditorMode(ctx, objectID)
	if err != nil {
		return zero, err
	}
	if err := ctx.Err(); err != nil {
		return zero, err
	}
	if value.Contract != ManagedDocumentEditorModeContract ||
		value.SpaceID != sp.Id() || value.ObjectID != objectID ||
		!value.CurrentReaderCheckedAtObservation || len(value.NativeFrontier) == 0 {
		return zero, ErrManagedDocumentEditorModeUnavailable
	}
	switch value.Mode {
	case ManagedDocumentEditorModeLegacy:
		if value.HasStructuralControls {
			return zero, ErrManagedDocumentEditorModeUnavailable
		}
	case ManagedDocumentEditorModeStructuralRequired:
		if !value.HasStructuralControls {
			return zero, ErrManagedDocumentEditorModeUnavailable
		}
	default:
		return zero, ErrManagedDocumentEditorModeUnavailable
	}
	seen := make(map[string]struct{}, len(value.NativeFrontier))
	for _, id := range value.NativeFrontier {
		if id == "" {
			return zero, ErrManagedDocumentEditorModeUnavailable
		}
		if _, found := seen[id]; found {
			return zero, ErrManagedDocumentEditorModeUnavailable
		}
		seen[id] = struct{}{}
	}
	value.NativeFrontier = append([]string(nil), value.NativeFrontier...)
	return value, nil
}
