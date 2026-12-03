package structural

// These are closed comparison DATA. Only the original native object verifies
// the signed asset and current causal window; no field grants storage authority.
const ManagedAssetAppendContract = "pinkha-structural-managed-asset-append-v1"
const ManagedAssetReferenceContract = "pinkha-structural-managed-asset-reference-v1"
const ManagedAssetReferenceReadContract = "pinkha-structural-managed-asset-reference-read-v1"
const ManagedAssetRecordContract = "pinkha-structural-managed-asset-record-v1"
const ManagedAssetBlockType = "managed_asset"

type ManagedAssetMetadata struct {
	FileID   string `json:"fileId"`
	ObjectID string `json:"objectId"`
	Name     string `json:"name"`
	Mime     string `json:"mime"`
	Size     int64  `json:"size"`
	SHA256   string `json:"sha256"`
}
type ManagedAssetRecord struct {
	Contract          string
	AccountID         string
	SpaceID           string
	ObjectID          string
	ChangeID          string
	RawSHA256         string
	PayloadSHA256     string
	NativeDataType    string
	NativeDataVersion string
	Asset             ManagedAssetMetadata
}
type ManagedAssetReferenceInsert struct {
	TargetID     string
	Placement    string
	AssetRecord  ManagedAssetRecord
	Presentation string
}
type ManagedAssetReferenceMove struct{ BlockID, TargetID, Placement string }
type ManagedAssetReferenceRemove struct{ BlockID string }
type ManagedAssetReferenceOperation struct {
	Kind   string
	Insert *ManagedAssetReferenceInsert
	Move   *ManagedAssetReferenceMove
	Remove *ManagedAssetReferenceRemove
}
type ManagedAssetReferenceValue struct {
	Contract     string
	AssetRecord  ManagedAssetRecord
	Presentation string
}
type ManagedAssetReferenceReadRow struct {
	BlockID       string
	Type          string
	ContentSHA256 string
	Supported     bool
	Reference     *ManagedAssetReferenceValue
}
