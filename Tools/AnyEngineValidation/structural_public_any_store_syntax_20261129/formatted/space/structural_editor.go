package space

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// This optional candidate API uses an explicit v2 contract. Implementing or
// discovering the interface is not a runtime qualification or a feature grant.
// Existing ObjectService and ordinary editor APIs are unchanged. Unsupported
// runtimes must refuse, never certify an empty/current structural projection.
const StructuralEditorServiceContract = "pinkha-structural-editor-service-v2"

var (
	ErrStructuralEditorProtocol    = errors.New("space: unsupported structural editor contract")
	ErrStructuralEditorUnavailable = errors.New("space: verified structural editor owner unavailable")
	ErrStructuralEditorRejected    = errors.New("space: structural editor group was rejected")
)

// These aliases expose only the closed comparison/operation DATA grammar.
// They contain no native tree, key, journal, callback, authority token or local
// apply sequence. Actual epoch/current-writer/frontier admission stays native.
type StructuralEditorGroup = structural.Group
type StructuralEditorGuard = structural.Guard
type StructuralEditorExpectedField = structural.ExpectedField
type StructuralEditorWrite = structural.Write
type StructuralEditorValue = structural.Value
type StructuralEditorBirth = structural.Birth
type StructuralEditorTarget = structural.Target
type StructuralEditorMove = structural.Move
type StructuralEditorBindingRecord = structural.Binding
type StructuralEditorOutcome = structural.Outcome

const (
	StructuralEditorEdit       = structural.Edit
	StructuralEditorStructural = structural.Structural
	StructuralEditorUndo       = structural.Undo
	StructuralEditorRedo       = structural.Redo
)

// Binding is comparison data for one actual private journal generation.
// Reusing an operation never authorizes rebinding to a different first intent.
type StructuralEditorBinding struct {
	StoreID     string
	AccountID   string
	SpaceID     string
	ObjectID    string
	OperationID string
}

type StructuralEditorReadRequest struct {
	Contract string
	ObjectID string
	EpochCID string
}

type StructuralEditorSourceRequest struct {
	Contract string
	ObjectID string
	EpochCID string
	RowIDs   []string
}

type StructuralEditorPreparationCapture struct {
	Contract    string
	ObjectID    string
	EpochCID    string
	OperationID string
	RowIDs      []string
}

type StructuralEditorMark struct {
	Marker                  string
	StartUTF16, LengthUTF16 int
}

type StructuralEditorBlock struct {
	ID, OriginID, BirthCID, StateWriter string
	Type, ParentID, Position            string
	RawText, DisplayText                string
	Editable, Literal                   bool
	Marks                               []StructuralEditorMark
	CanonicalContent                    []byte
	ContentSHA256                       string
	ParentCapturedID, ParentOriginID    string
}

type StructuralEditorLineage struct {
	ID, OriginID, BirthCID, StateWriter string
	Active, PermanentlyDeleted          bool
}

// An owned observation of one exact signed frontier, always provisional.
// Position is LOCAL DATA only; it is not a writer identity or progress token.
type StructuralEditorRead struct {
	Contract, Grammar                                                        string
	SpaceID, ObjectID, Dataset                                               string
	EpochCID, SeedActivationCID, SeedSHA256, HistorySHA256, ProjectionSHA256 string
	NativeFrontier                                                           []string
	LocalAddSeq, LocalApplySeq                                               uint64
	Blocks                                                                   []StructuralEditorBlock
	Bindings                                                                 []StructuralEditorBindingRecord
	Lineage                                                                  []StructuralEditorLineage
	Outcomes                                                                 []StructuralEditorOutcome
	RetiredMarkers, UnavailableMarkers                                       []string
	CurrentSignedFrontierVerified                                            bool
	WholeGroupSemanticsVerified                                              bool
	AtomicallyPublished                                                      bool
	Provisional                                                              bool
	CurrentWriterLeaseGranted                                                bool
}

type StructuralEditorSource struct {
	Contract          string
	Read              *StructuralEditorRead
	Guards            []StructuralEditorGuard
	GuardLogicalBytes int
}

type StructuralEditorPreparationSource struct {
	Contract                           string
	Binding                            StructuralEditorBinding
	Source                             *StructuralEditorSource
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// An epoch follows a distinct already-signed seed activation. The operation ID
// is a NEW immutable reservation; an old seed operation collides, not upgrades.
type StructuralEditorEpochInput struct {
	Contract           string
	Binding            StructuralActivationBinding
	SeedActivationCID  string
	ExpectedSeedSHA256 string
}

type StructuralEditorEpochReceipt struct {
	Contract, Grammar                                   string
	Binding                                             StructuralActivationBinding
	SeedActivationCID, SeedSHA256, SeedCheckpointSHA256 string
	ChangeID, RawSHA256, PayloadSHA256                  string
	NativeParents                                       []string
	State                                               string
	NativeRecordObserved                                bool
	CurrentWriterCheckedAtAdmission                     bool
	ProjectionQualified                                 bool
}

// The whole Group and current source comparisons are DATA. The native producer
// independently recaptures and validates the actual signed history, guards,
// materialized bytes/topology/semantic bindings and future complete fold.
type StructuralEditorGroupInput struct {
	Contract                                                                  string
	Binding                                                                   StructuralEditorBinding
	EpochCID, SeedActivationCID, ExpectedSeedSHA256, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                                     []string
	Group                                                                     StructuralEditorGroup
}

type StructuralEditorGroupReceipt struct {
	Contract, Grammar                                                 string
	Binding                                                           StructuralEditorBinding
	EpochCID, SeedActivationCID, SeedSHA256, ExpectedProjectionSHA256 string
	ChangeID, RawSHA256, PayloadSHA256                                string
	NativeParents, NativeRecordIDs                                    []string
	State                                                             string
	NativeRecordObserved                                              bool
	CurrentWriterCheckedAtAdmission                                   bool
	CandidateSemanticsCheckedAtAdmission                              bool
	CurrentWriterLeaseGranted                                         bool
	ProjectionQualified                                               bool
	GlobalConflictAcceptanceFinal                                     bool
}

// Prepare never appends. Commit appends at most the first durably reserved
// envelope; every ambiguous error must reconcile the SAME complete input.
// Record presence is not projection success. Read must independently verify
// and publish the signed current state. No caller-supplied budgets exist here.
type StructuralEditorService interface {
	ReadStructuralEditor(ctx context.Context, request StructuralEditorReadRequest) (*StructuralEditorRead, error)
	ReadStructuralEditorSource(ctx context.Context, request StructuralEditorSourceRequest) (*StructuralEditorSource, error)
	CaptureStructuralEditorPreparation(ctx context.Context, request StructuralEditorPreparationCapture) (*StructuralEditorPreparationSource, error)
	PrepareStructuralEditorEpoch(ctx context.Context, input StructuralEditorEpochInput) (*StructuralEditorEpochReceipt, error)
	CommitStructuralEditorEpoch(ctx context.Context, input StructuralEditorEpochInput) (*StructuralEditorEpochReceipt, error)
	StructuralEditorEpochStatus(ctx context.Context, input StructuralEditorEpochInput) (*StructuralEditorEpochReceipt, error)
	PrepareStructuralEditorGroup(ctx context.Context, input StructuralEditorGroupInput) (*StructuralEditorGroupReceipt, error)
	CommitStructuralEditorGroup(ctx context.Context, input StructuralEditorGroupInput) (*StructuralEditorGroupReceipt, error)
	StructuralEditorGroupStatus(ctx context.Context, input StructuralEditorGroupInput) (*StructuralEditorGroupReceipt, error)
}

// Conflict contains only bounded native identity and the reducer's typed
// outcome. It never prints encrypted envelopes, plaintext groups or keys.
type StructuralEditorConflict struct {
	ChangeID, Status, Code string
}

func (e *StructuralEditorConflict) Error() string {
	return "space: structural group " + e.ChangeID + " refused: " + e.Status + "/" + e.Code
}
func (e *StructuralEditorConflict) Unwrap() error { return ErrStructuralEditorRejected }
