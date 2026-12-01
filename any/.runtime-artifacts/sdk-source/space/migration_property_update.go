package space

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
)

const PreparedPropertyUpdateContract = migrationintent.PropertyUpdateContract

// MigrationPropertyUpdateSpec is one nonempty synced SET on an existing ordinary
// object's declared owner. Membership and definition mutations are not admitted.
// ExpectedApplySeq is the native _applySeq read from this exact durable store.
type MigrationPropertyUpdateSpec struct {
	ObjectID         string         `json:"objectId"`
	OwnerID          string         `json:"ownerId"`
	Patch            map[string]any `json:"patch"`
	ExpectedApplySeq uint64         `json:"expectedApplySeq"`
}

type MigrationPropertyUpdateCapabilities struct {
	Contract        string `json:"contract"`
	StoreID         string `json:"storeId"`
	AccountID       string `json:"accountId"`
	SpaceID         string `json:"spaceId"`
	PropertyUpdate  int    `json:"propertyUpdate"`
	MaxPatchKeys    int    `json:"maxPatchKeys"`
	NetworkVerified bool   `json:"networkVerified"`
}

// MigrationPropertyValidator runs under the actual object and definition locks.
// It must be pure: no I/O, writes, recursive SDK calls, or mutations of arguments.
// Native membership, scope, kind and revision checks always run, even when nil.
type MigrationPropertyValidator func(ownerID string, patch map[string]any, definitions []PropertyDef) error

type PreparedPropertyUpdateService interface {
	MigrationPropertyUpdateCapabilities(context.Context) (MigrationPropertyUpdateCapabilities, error)
	PrepareMigrationPropertyUpdate(context.Context, MigrationInput, MigrationPropertyUpdateSpec, MigrationPropertyValidator) (MigrationReceipt, error)
	CommitMigrationPropertyUpdate(context.Context, MigrationCommit, MigrationPropertyValidator) (MigrationReceipt, error)
	MigrationPropertyUpdateStatus(context.Context, string, MigrationPropertyValidator) (MigrationReceipt, error)
}
