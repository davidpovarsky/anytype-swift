package space

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralManagedAssetAppendContract = structural.ManagedAssetAppendContract
const StructuralManagedAssetReferenceContract = structural.ManagedAssetReferenceContract
const StructuralManagedAssetReferenceReadContract = structural.ManagedAssetReferenceReadContract
const StructuralManagedAssetPreflightContract = "pinkha-structural-managed-asset-preflight-v1"
const StructuralManagedAssetAppendRecordContract = "pinkha-structural-managed-asset-append-record-v1"

type StructuralManagedAssetMetadata = structural.ManagedAssetMetadata
type StructuralManagedAssetRecord = structural.ManagedAssetRecord
type StructuralManagedAssetReferenceOperation = structural.ManagedAssetReferenceOperation
type StructuralManagedAssetReferenceInsert = structural.ManagedAssetReferenceInsert
type StructuralManagedAssetReferenceMove = structural.ManagedAssetReferenceMove
type StructuralManagedAssetReferenceRemove = structural.ManagedAssetReferenceRemove
type StructuralManagedAssetReferenceValue = structural.ManagedAssetReferenceValue
type StructuralManagedAssetReferenceReadRow = structural.ManagedAssetReferenceReadRow

type StructuralManagedAssetAppendCapture struct {
	Contract, ObjectID, EpochCID, OperationID, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                               []string
	Upload                                                              ManagedAssetUpload
}
type StructuralManagedAssetAppendInput struct {
	Contract                                                                  string
	Binding                                                                   StructuralEditorBinding
	EpochCID, SeedActivationCID, ExpectedSeedSHA256, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                                     []string
	Upload                                                                    ManagedAssetUpload
	AssetID                                                                   string
}
type StructuralManagedAssetAppendProposal struct {
	Contract                           string
	Request                            StructuralManagedAssetAppendCapture
	Input                              StructuralManagedAssetAppendInput
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
	SignedEnvelopeAdmissionEstablished bool
}
type StructuralManagedAssetPreflight struct {
	Contract                     string
	SignedEnvelopeBytes          int
	EncodedPayloadBytes          int
	DecodedPayloadWithinBound    bool
	FutureHistoryWithinBound     bool
	JournalEntryWithinBound      bool
	MaximumUploadBytes           int
	MaximumEnvelopeBytes         int
	MaximumDecodedPayloadBytes   int
	MaximumHistoryLogicalBytes   int
	MaximumJournalEntryBytes     int
	AllUploadsAtMaximumSupported bool
	CurrentWriterLeaseGranted    bool
}
type StructuralManagedAssetAppendRecord struct {
	Contract                                                          string
	Binding                                                           StructuralEditorBinding
	EpochCID, SeedActivationCID, SeedSHA256, ExpectedProjectionSHA256 string
	NativeParents                                                     []string
	IntentSHA256                                                      string
	AssetRecord                                                       StructuralManagedAssetRecord
	Preflight                                                         StructuralManagedAssetPreflight
}
type StructuralManagedAssetAppendResult struct {
	Contract                             string
	Record                               *StructuralManagedAssetAppendRecord
	State                                string
	NativeRecordObserved                 bool
	AssetContentReadbackVerified         bool
	CurrentWriterCheckedAtAdmission      bool
	CandidateSemanticsCheckedAtAdmission bool
	CurrentWriterLeaseGranted            bool
	EditorReferenceCreated               bool
	ProjectionQualified                  bool
	GlobalConflictAcceptanceFinal        bool
}
type StructuralManagedAssetReferenceCapture struct {
	Contract, ObjectID, EpochCID, OperationID, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                               []string
	Operation                                                           StructuralManagedAssetReferenceOperation
}
type StructuralManagedAssetReferenceInput struct {
	Contract  string
	Operation StructuralManagedAssetReferenceOperation
	Input     StructuralEditorGroupInput
}
type StructuralManagedAssetReferenceProposal struct {
	Contract                           string
	Request                            StructuralManagedAssetReferenceCapture
	Input                              StructuralManagedAssetReferenceInput
	FocusID                            string
	FocusBirth                         *int
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}
type StructuralManagedAssetReferenceResult struct {
	Contract string
	Record   *StructuralEditorGroupReceipt
}
type StructuralManagedAssetReferenceReadRequest struct{ Contract, ObjectID, EpochCID string }
type StructuralManagedAssetReferenceReadResult struct {
	Contract   string
	Window     *TorahQuoteAssociationRead
	References []StructuralManagedAssetReferenceReadRow
}

// Optional service: source availability only. Existing services and their
// reject behavior remain unchanged. Binary bytes occur only at Prepare.
type StructuralManagedAssetsService interface {
	CaptureStructuralManagedAsset(context.Context, StructuralManagedAssetAppendCapture) (*StructuralManagedAssetAppendProposal, error)
	PrepareStructuralManagedAsset(context.Context, StructuralManagedAssetAppendInput, []byte) (*StructuralManagedAssetAppendResult, error)
	CommitStructuralManagedAsset(context.Context, StructuralManagedAssetAppendInput) (*StructuralManagedAssetAppendResult, error)
	StructuralManagedAssetStatus(context.Context, StructuralManagedAssetAppendInput) (*StructuralManagedAssetAppendResult, error)
	CaptureStructuralManagedAssetReference(context.Context, StructuralManagedAssetReferenceCapture) (*StructuralManagedAssetReferenceProposal, error)
	PrepareStructuralManagedAssetReference(context.Context, StructuralManagedAssetReferenceInput) (*StructuralManagedAssetReferenceResult, error)
	CommitStructuralManagedAssetReference(context.Context, StructuralManagedAssetReferenceInput) (*StructuralManagedAssetReferenceResult, error)
	StructuralManagedAssetReferenceStatus(context.Context, StructuralManagedAssetReferenceInput) (*StructuralManagedAssetReferenceResult, error)
	ReadStructuralManagedAssetReferences(context.Context, StructuralManagedAssetReferenceReadRequest) (*StructuralManagedAssetReferenceReadResult, error)
}
