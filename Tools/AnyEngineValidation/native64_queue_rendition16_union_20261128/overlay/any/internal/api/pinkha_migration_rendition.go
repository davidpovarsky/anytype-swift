package api

// Rendition preparation keeps bytes in a bounded binary body. The small
// immutable source/native specification uses the existing strict header.
type MigrationRenditionCapabilities struct {
	Contract             string "json:\"contract\""
	RenditionContract    string "json:\"renditionContract\""
	StoreID              string "json:\"storeId\""
	AccountID            string "json:\"accountId\""
	SpaceID              string "json:\"spaceId\""
	PreparedRendition    int    "json:\"preparedRendition\""
	MaximumBytes         int    "json:\"maximumBytes\""
	MaximumInlineBytes   int    "json:\"maximumInlineBytes\""
	SamePlanOriginalOnly bool   "json:\"samePlanOriginalOnly\""
	ObservedUniqueTag    bool   "json:\"observedUniqueTag\""
	NetworkVerified      bool   "json:\"networkVerified\""
	ImageType            int    "json:\"imageType\""
}

type MigrationRenditionOriginal struct {
	Kind        *string "json:\"kind\""
	IntentID    *string "json:\"intentId\""
	Fingerprint *string "json:\"fingerprint\""
	FileID      *string "json:\"fileId\""
	SourceKey   *string "json:\"sourceKey\""
	SpecSHA256  *string "json:\"specSHA256\""
}

type MigrationRenditionSpec struct {
	OwnerObjectID *string                     "json:\"ownerObjectId\""
	Original      *MigrationRenditionOriginal "json:\"original\""
	Variant       *string                     "json:\"variant\""
	Name          *string                     "json:\"name\""
	Mime          *string                     "json:\"mime\""
	Size          *int64                      "json:\"size\""
	ContentSHA256 *string                     "json:\"contentSHA256\""
}
