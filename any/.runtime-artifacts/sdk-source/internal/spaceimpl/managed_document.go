package spaceimpl

import (
	"context"
	"fmt"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/spaceobjects"
	"github.com/anyproto/any-sync-sdk/space"
)

// Keep ordinary object creation byte-for-byte equivalent. A managed root is
// only minted for a new explicit page, not copies or existing encrypted trees.
// The intentionally narrow bootstrap avoids copying arbitrary private metadata.
func managedDocumentCreateOpts(opts space.CreateObjectOpts) (spaceobjects.CreateOpts, error) {
	if !opts.ManagedPlaintext {
		return spaceobjects.CreateOpts{ChangeType: objectChangeType}, nil
	}
	if opts.Type != "page" || opts.From != "" || len(opts.Collections) != 0 {
		return spaceobjects.CreateOpts{}, fmt.Errorf("%w: managed plaintext requires a new plain page", crdt.ErrValidation)
	}
	for owner, patch := range opts.InitialProperties {
		for field := range patch {
			if owner != "any" || field != "name" {
				return spaceobjects.CreateOpts{}, fmt.Errorf("%w: managed plaintext bootstrap allows only the page name", crdt.ErrValidation)
			}
		}
	}
	return spaceobjects.CreateOpts{ChangeType: spaceobjects.ManagedDocumentChangeType, Unencrypted: true}, nil
}

func (o *objectService) IsManagedPlaintextDocument(ctx context.Context, id string) (bool, error) {
	if _, err := o.Get(ctx, id); err != nil {
		return false, err
	}
	return o.parent.store.IsManagedPlaintextDocument(ctx, id)
}
