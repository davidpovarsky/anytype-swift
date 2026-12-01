package space

import (
	"context"
	"encoding/json"
)

// PreparedImmutableRecordContract creates one record in an existing, native
// write-once records dataset. It does not make a user property derived, grant
// source admission, or permit caller-signed native changes.
const PreparedImmutableRecordContract = "pinkha-native-prepared-immutable-record-v1"

type PreparedImmutableRecordService interface {
	MigrationImmutableRecordCapabilities(context.Context) (MigrationImmutableRecordCapabilities, error)
	MigrationImmutableRecordSchema(context.Context, string, string) (MigrationImmutableRecordSchema, error)
	PrepareMigrationImmutableRecord(context.Context, MigrationInput, MigrationImmutableRecordSpec) (MigrationReceipt, error)
	CommitMigrationImmutableRecord(context.Context, MigrationCommit) (MigrationReceipt, error)
	MigrationImmutableRecordStatus(context.Context, string) (MigrationReceipt, error)
}

type MigrationImmutableRecordCapabilities struct {
	Contract        string `json:"contract"`
	StoreID         string `json:"storeId"`
	AccountID       string `json:"accountId"`
	SpaceID         string `json:"spaceId"`
	ImmutableRecord int    `json:"immutableRecord"`
	MaxFields       int    `json:"maxFields"`
	NetworkVerified bool   `json:"networkVerified"`
}

type MigrationImmutableRecordSchema struct {
	Contract     string          `json:"contract"`
	OwnerTypeID  string          `json:"ownerTypeId"`
	Dataset      string          `json:"dataset"`
	SchemaSHA256 string          `json:"schemaSHA256"`
	Schema       json.RawMessage `json:"schema"`
}

type MigrationImmutableRecordSpec struct {
	ObjectID     string         `json:"objectId"`
	OwnerTypeID  string         `json:"ownerTypeId"`
	Dataset      string         `json:"dataset"`
	SchemaSHA256 string         `json:"schemaSHA256"`
	Values       map[string]any `json:"values"`
}
