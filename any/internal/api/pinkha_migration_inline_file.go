package api

// Inline files have a separate opt-in capability; general file migration remains disabled.
type MigrationInlineFileCapabilities struct {
	Contract           string `json:"contract"`
	StoreID            string `json:"storeId"`
	AccountID          string `json:"accountId"`
	SpaceID            string `json:"spaceId"`
	InlineFile         int    `json:"inlineFile"`
	MaximumInlineBytes int    `json:"maximumInlineBytes"`
	File               int    `json:"file"`
	NetworkVerified    bool   `json:"networkVerified"`
}

const MigrationInlineFileMaximumBytes = 4095

// Pointer fields distinguish an explicit empty file/name/mime from omitted or null input.
type MigrationInlineFileSpec struct {
	OwnerObjectID *string `json:"ownerObjectId"`
	Name          *string `json:"name"`
	Mime          *string `json:"mime"`
	Content       *string `json:"content"`
	ContentSHA256 *string `json:"contentSHA256"`
}
