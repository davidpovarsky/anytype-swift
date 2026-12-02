package space

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Candidate contract DATA only. No implementation, route registration,
// capability, native authority, new owner or protected journal is added by
// declaring this optional service. The original v2 contract stays unchanged.
const TorahQuoteInsertionContract = structural.TorahQuoteDataVersion
const TorahQuoteEditorGrammar = structural.TorahQuoteDataVersion
const TorahQuoteSourceCaptureContract = structural.TorahQuoteSourceCaptureContract

type TorahQuoteSourceEncoding = structural.TorahQuoteSourceEncoding
type TorahQuoteAnnotationCapture = structural.TorahQuoteAnnotationCapture
type TorahQuoteSourceCapture = structural.TorahQuoteSourceCapture
type TorahQuotePlacement = structural.TorahQuotePlacement
type TorahQuoteDirection = structural.TorahQuoteDirection
type TorahQuoteSelection = structural.TorahQuoteSelection
type TorahQuoteBaseline = structural.TorahQuoteBaseline
type TorahQuoteCompound = structural.TorahQuoteGroup
type TorahQuoteEffect = structural.TorahQuoteEffect
type TorahQuoteTargetState = structural.TorahQuoteTargetState

const (
	TorahQuotePinkhaPayload        = structural.TorahQuotePinkhaPayload
	TorahQuoteOtzariaLocator       = structural.TorahQuoteOtzariaLocator
	TorahQuoteOtzariaActionRef     = structural.TorahQuoteOtzariaActionRef
	TorahQuoteBeforeTarget         = structural.TorahQuoteBeforeTarget
	TorahQuoteAfterLastVisible     = structural.TorahQuoteAfterLastVisible
	TorahQuoteDirectionNatural     = structural.TorahQuoteDirectionNatural
	TorahQuoteDirectionLeftToRight = structural.TorahQuoteDirectionLeftToRight
	TorahQuoteDirectionRightToLeft = structural.TorahQuoteDirectionRightToLeft
	TorahQuoteTargetActive         = structural.TorahQuoteTargetActive
	TorahQuoteTargetInactive       = structural.TorahQuoteTargetInactive
	TorahQuoteTargetPermanent      = structural.TorahQuoteTargetPermanent
	TorahQuoteTargetUnborn         = structural.TorahQuoteTargetUnborn
)

// Capture is writer-side preparation DATA, never an append. Native derives
// the actual Store binding, whole guards, quote fields and original ordering.
// The caller supplies the exact prior read and selection; stale comparisons
// refuse. TargetBlockID is nonempty only for before-target. After-last-visible
// is resolved by the original native editor allocator, not a fabricated ID.
// The original presentation owner must check scene/focus and provider capture
// currentness separately; these source bytes cannot establish either fact.
type TorahQuoteInsertionCapture struct {
	Contract                                                                string
	ObjectID, EpochCID, OperationID                                         string
	ExpectedSeedActivationCID, ExpectedSeedSHA256, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                                   []string
	Selection                                                               TorahQuoteSelection
	Placement                                                               TorahQuotePlacement
	TargetBlockID                                                           string
	QuoteUTF8                                                               []byte
	QuoteDirection                                                          TorahQuoteDirection
	// Exact original host escapeLiteral output; independently bounded to 64 KiB.
	// The native original parser must join visible bytes before preparation.
	QuoteInlineUTF8 []byte
	Source          TorahQuoteSourceCapture
}

type TorahQuoteInsertionPreparationSource struct {
	Contract                           string
	Binding                            StructuralEditorBinding
	Compound                           TorahQuoteCompound
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// Prepare/commit/status all retain this SAME complete immutable input. Status
// cannot recapture, prepare, append, refresh the baseline or replace an intent.
type TorahQuoteInsertionInput struct {
	Contract string
	Binding  StructuralEditorBinding
	Compound TorahQuoteCompound
}

// Record uses the original small native receipt shape with the NEW explicit
// Contract/Grammar. It is not an old v2 group. No full Editor or source payload
// is returned here: original protected ACK journal records are bounded to 1 MiB.
type TorahQuoteInsertionReceipt struct {
	Contract                  string
	Record                    *StructuralEditorGroupReceipt
	InputSHA256, SourceSHA256 string
	BirthOrdinal              int
	FinalBlockID              string
}

// This current observation is separate from the historical signed record.
// Neither record presence nor a current applied outcome means remote delivery
// or final global conflict acceptance. Native compares the receipt and the
// complete current fold before returning this correlated summary.
type TorahQuoteInsertionCurrent struct {
	EpochCID, SeedActivationCID, SeedSHA256, HistorySHA256, ProjectionSHA256        string
	NativeFrontier                                                                  []string
	Outcome                                                                         StructuralEditorOutcome
	FinalTargetState                                                                TorahQuoteTargetState
	FinalTargetReachable                                                            bool
	CurrentSignedFrontierVerified, WholeGroupSemanticsVerified, AtomicallyPublished bool
	Provisional                                                                     bool
	CurrentWriterLeaseGranted, GlobalConflictAcceptanceFinal                        bool
}

type TorahQuoteInsertionObservation struct {
	Contract string
	Receipt  *TorahQuoteInsertionReceipt
	// ready requires Current; unavailable/unknown preserve a verified Receipt
	// independently and never substitute an empty successful projection.
	CurrentState string
	Current      *TorahQuoteInsertionCurrent
}

type TorahQuoteInsertionReadRequest struct {
	Contract string
	ObjectID string
	// Empty means read-only discovery of the exact verified active epoch.
	// Missing, inactive, partial or unknown state is a typed refusal. No
	// writer capture, private journal reservation or cache-derived epoch.
	EpochCID string
}

// Complete bounded current closure. Editor reuses the ORIGINAL block parser,
// canonical content, topology, style and lineage DTO; its Grammar is explicitly
// TorahQuoteEditorGrammar. The old v2-only read/parser must refuse that grammar.
// Effects retains every operation collision variant, including losing births.
// Any filtering happens only after this complete fold, never in native proof.
type TorahQuoteAssociationRead struct {
	Contract                         string
	Editor                           *StructuralEditorRead
	Effects                          []TorahQuoteEffect
	CompleteOperationClosureVerified bool
}

type TorahQuoteInsertionService interface {
	CaptureTorahQuoteInsertion(context.Context, TorahQuoteInsertionCapture) (*TorahQuoteInsertionPreparationSource, error)
	PrepareTorahQuoteInsertion(context.Context, TorahQuoteInsertionInput) (*TorahQuoteInsertionObservation, error)
	CommitTorahQuoteInsertion(context.Context, TorahQuoteInsertionInput) (*TorahQuoteInsertionObservation, error)
	TorahQuoteInsertionStatus(context.Context, TorahQuoteInsertionInput) (*TorahQuoteInsertionObservation, error)
	ReadTorahQuoteInsertions(context.Context, TorahQuoteInsertionReadRequest) (*TorahQuoteAssociationRead, error)
}
