package space

import "context"

type managedPlaintextDocumentReader interface {
	IsManagedPlaintextDocument(context.Context, string) (bool, error)
}

// IsManagedPlaintextDocument reports the signed root class, not inferred
// encryption state, and fails closed when the candidate runtime is unavailable.
func IsManagedPlaintextDocument(ctx context.Context, sp Space, objectID string) (bool, error) {
	if sp == nil {
		return false, ErrCurrentWriterUnavailable
	}
	reader, ok := sp.Objects().(managedPlaintextDocumentReader)
	if !ok {
		return false, ErrCurrentWriterUnavailable
	}
	return reader.IsManagedPlaintextDocument(ctx, objectID)
}
