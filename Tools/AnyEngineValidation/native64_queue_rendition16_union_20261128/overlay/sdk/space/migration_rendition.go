package space

import (
	"context"
	"io"

	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
)

const PreparedRenditionContract = migrationintent.RenditionContract

var ErrMigrationRenditionAmbiguous = migrationintent.ErrRenditionAmbiguous

// PreparedRenditionService appends one exact sibling to a current committed
// original in the SAME native account/Space/store/plan. Ordinary Attach/Open
// and both original-file prepared contracts remain unchanged.
type PreparedRenditionService interface {
	PrepareMigrationRendition(context.Context, MigrationInput, MigrationRenditionSpec, io.Reader) (MigrationRenditionReceipt, error)
	MigrationRenditionStatus(context.Context, string) (MigrationRenditionReceipt, error)
	CommitMigrationRendition(context.Context, MigrationCommit) (MigrationRenditionReceipt, error)
}

type MigrationRenditionOriginal struct {
	Kind        string "json:\"kind\""
	IntentID    string "json:\"intentId\""
	Fingerprint string "json:\"fingerprint\""
	FileID      string "json:\"fileId\""
	SourceKey   string "json:\"sourceKey\""
	SpecSHA256  string "json:\"specSHA256\""
}

type MigrationRenditionSpec struct {
	OwnerObjectID string                     "json:\"ownerObjectId\""
	Original      MigrationRenditionOriginal "json:\"original\""
	Variant       string                     "json:\"variant\""
	Name          string                     "json:\"name\""
	Mime          string                     "json:\"mime\""
	Size          int64                      "json:\"size\""
	ContentSHA256 string                     "json:\"contentSHA256\""
}

// A successful completion is an observation of the exact native signed row,
// current original and unique observed tag, never ordinary first-match Open.
// Later synchronized ambiguity makes status fail closed. No response claims
// global cross-device uniqueness or network durability.
type MigrationRenditionReceipt struct {
	MigrationReceipt
	RenditionContract string "json:\"renditionContract\""
	OwnerObjectID      string "json:\"ownerObjectId\""
	FileID             string "json:\"fileId\""
	OriginalIntentID   string "json:\"originalIntentId\""
	OriginalFileID     string "json:\"originalFileId\""
	Variant            string "json:\"variant\""
	ContentSHA256      string "json:\"contentSHA256\""
	Size               int64  "json:\"size\""
	Inline             bool   "json:\"inline\""
	RootCID            string "json:\"rootCid,omitempty\""
	LocalFileComplete  bool   "json:\"localFileComplete\""
	NetworkVerified    bool   "json:\"networkVerified\""
}
