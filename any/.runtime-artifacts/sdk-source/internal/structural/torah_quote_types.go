package structural

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"
	"unicode/utf8"
)

// This is a new, unregistered compound DATA grammar. The existing v2 epoch
// and Group bytes are retained; a v2 reader cannot interpret or ignore this
// carrier. Native identity, signed history, current ACL, journal, publication
// and provider source validation remain separate integration prerequisites.
const TorahQuoteDataVersion = "pinkha-torah-quote-insertion-v1"
const TorahQuoteNativeDataType = "pinkha_torah_quote_group_v1"
const TorahQuoteSourceCaptureContract = "pinkha-torah-source-capture-v1"
const TorahQuoteProjectionContract = "pinkha-torah-quote-projection-data-v1"

const TorahQuoteSourceBytes = 64 << 10
const TorahQuoteTextBytes = 64 << 10

var (
	ErrTorahQuoteInput       = errors.New("structural: invalid Torah quote compound data")
	ErrTorahQuoteUnsupported = errors.New("structural: Torah quote carrier requires its explicit reader")
)

const (
	TorahQuoteOperationCollision  Code = "torah-quote-operation-collision"
	TorahQuoteDuplicate           Code = "torah-quote-duplicate-candidate"
	TorahQuoteMutationUnsupported Code = "torah-quote-mutation-unsupported"
)

// These tags identify ORIGINAL provider serialization, not new normalized
// locator schemas. In particular ActionTextRef can retain revisions that the
// original TextLocator conversion explicitly refuses to discard.
type TorahQuoteSourceEncoding string

const (
	TorahQuotePinkhaPayload    TorahQuoteSourceEncoding = "pinkhaSourceQuotePayload"
	TorahQuoteOtzariaLocator   TorahQuoteSourceEncoding = "otzariaTextLocator"
	TorahQuoteOtzariaActionRef TorahQuoteSourceEncoding = "otzariaActionTextRef"
)

// Every byte vector is opaque original source data. No native external-format
// parser, corpus-currentness assertion, alias registration or UUID allocation
// is supplied here. A quote-only reference must keep Annotation nil.
type TorahQuoteAnnotationCapture struct {
	IdentityNamespace      string
	AnnotationUUID         string
	OriginalEnvelope       []byte
	OriginalAliases        []byte
	OriginalCloudKitRecord []byte
}

type TorahQuoteSourceCapture struct {
	Contract                 string
	ProviderID               string
	Encoding                 TorahQuoteSourceEncoding
	OriginalCarrier          []byte
	OriginalAnchorCapture    []byte
	OriginalProviderRevision []byte
	Annotation               *TorahQuoteAnnotationCapture
}

type TorahQuotePlacement string

const (
	TorahQuoteBeforeTarget     TorahQuotePlacement = "before-target"
	TorahQuoteAfterLastVisible TorahQuotePlacement = "after-last-visible"
)

// Exact ORIGINAL AnyWritingDirection/native style spellings. The host maps
// transfer rtl/ltr/other to rightToLeft/leftToRight/natural before capture.
// This native contract requires an explicit value and never reads direction
// from the opaque provider carrier or silently accepts an unknown value.
type TorahQuoteDirection string

const (
	TorahQuoteDirectionNatural     TorahQuoteDirection = "natural"
	TorahQuoteDirectionLeftToRight TorahQuoteDirection = "leftToRight"
	TorahQuoteDirectionRightToLeft TorahQuoteDirection = "rightToLeft"
)

func validTorahQuoteDirection(value TorahQuoteDirection) bool {
	return value == TorahQuoteDirectionNatural || value == TorahQuoteDirectionLeftToRight || value == TorahQuoteDirectionRightToLeft
}

// Placement preserves the original insertQuote new-block action. Selection is
// a captured destination precondition, not a caret split or replacement.
// Native Object must join these DATA fields to its actual current projection.
// Scene/focus generation remains the original host write owner's responsibility.
type TorahQuoteSelection struct {
	BlockID       string
	StateWriter   string
	ContentSHA256 string
	StartUTF16    int
	LengthUTF16   int
}

type TorahQuoteBaseline struct {
	SeedActivationCID string
	SeedSHA256        string
	ProjectionSHA256  string
	NativeParents     []string
	Placement         TorahQuotePlacement
	AnchorID          string
	Selection         TorahQuoteSelection
}

// The source capture and operation identity are IN the signed compound body.
// The original journal's operation is 64 lowercase hex, not canonical claim
// operation32 and not an annotation UUID. There is exactly one NEW quote birth.
// Its physical ID is never a payload field: ResolveRecordIds supplies it from
// the original actual native CID and the declared birth ordinal.
type TorahQuoteGroup struct {
	Contract       string
	OperationID    string
	Baseline       TorahQuoteBaseline
	Group          Group
	QuoteBirth     int
	QuoteUTF8      []byte
	QuoteDirection TorahQuoteDirection
	Source         TorahQuoteSourceCapture
}

type TorahQuoteTargetState string

const (
	TorahQuoteTargetActive    TorahQuoteTargetState = "active"
	TorahQuoteTargetInactive  TorahQuoteTargetState = "inactive"
	TorahQuoteTargetPermanent TorahQuoteTargetState = "permanent"
	TorahQuoteTargetUnborn    TorahQuoteTargetState = "not-applied"
)

// Effect joins immutable historical INPUT DATA with a separate current fold
// outcome/reachability. This pure package authenticates neither observation.
// Object must verify every signed native envelope and publish one whole batch.
// No field represents remote delivery, final global acceptance or a write lease.
type TorahQuoteEffect struct {
	OperationID        string
	InputSHA256        string
	ChangeID           string
	Creator            string
	ACLHeadID          string
	BirthOrdinal       int
	FinalBlockID       string
	QuoteUTF8          []byte
	QuoteDirection     TorahQuoteDirection
	Source             TorahQuoteSourceCapture
	SourceCaptureBytes []byte
	SourceSHA256       string
	CurrentOutcome     Outcome
	CurrentTargetState TorahQuoteTargetState
}

type TorahQuoteProjection struct {
	Contract          string
	Editor            EditorLifecycleProjection
	Effects           []TorahQuoteEffect
	PreparedCandidate bool
}

func torahQuoteText(value string, required bool, limit int) bool {
	return (!required || value != "") && len(value) <= limit && utf8.ValidString(value) && !strings.ContainsRune(value, 0)
}

func torahQuoteUUID(value string) bool {
	if len(value) != 36 {
		return false
	}
	for i, c := range value {
		if i == 8 || i == 13 || i == 18 || i == 23 {
			if c != '-' {
				return false
			}
		} else if !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f' || c >= 'A' && c <= 'F') {
			return false
		}
	}
	return true // Preserve the original spelling; do not normalize an identity.
}

func torahQuoteSourceSize(source TorahQuoteSourceCapture) (int, error) {
	if source.Contract != TorahQuoteSourceCaptureContract || !torahQuoteText(source.ProviderID, true, 256) ||
		len(source.OriginalCarrier) == 0 || !utf8.Valid(source.OriginalCarrier) {
		return 0, ErrTorahQuoteInput
	}
	switch source.Encoding {
	case TorahQuotePinkhaPayload, TorahQuoteOtzariaLocator, TorahQuoteOtzariaActionRef:
	default:
		return 0, ErrTorahQuoteInput
	}
	total := len(source.ProviderID) + len(source.OriginalCarrier) + len(source.OriginalAnchorCapture) + len(source.OriginalProviderRevision)
	if source.Annotation != nil {
		a := source.Annotation
		if !torahQuoteText(a.IdentityNamespace, true, 1024) || !torahQuoteUUID(a.AnnotationUUID) || len(a.OriginalEnvelope) == 0 {
			return 0, ErrTorahQuoteInput
		}
		total += len(a.IdentityNamespace) + len(a.AnnotationUUID) + len(a.OriginalEnvelope) + len(a.OriginalAliases) + len(a.OriginalCloudKitRecord)
	}
	if total > TorahQuoteSourceBytes {
		return 0, ErrLimit
	}
	return total, nil
}

func validateTorahQuoteGroup(scope Scope, input TorahQuoteGroup, limits Limits) error {
	if !limits.valid() || !validScope(scope) || scope.Dataset != "editor_blocks" ||
		input.Contract != TorahQuoteDataVersion || !nativeDigest(input.OperationID) ||
		input.Group.Kind != Structural || input.Group.InverseOf != "" ||
		len(input.Group.Births) != 1 || input.QuoteBirth != 0 || input.Group.Births[0].RestoreOf != "" ||
		len(input.Group.Writes) != 0 || len(input.Group.Consumes) != 0 || len(input.Group.Moves) != 0 ||
		len(input.Group.Guards) == 0 || len(input.QuoteUTF8) == 0 || len(input.QuoteUTF8) > TorahQuoteTextBytes ||
		!utf8.Valid(input.QuoteUTF8) || bytes.IndexByte(input.QuoteUTF8, 0) >= 0 || !validTorahQuoteDirection(input.QuoteDirection) {
		return ErrTorahQuoteInput
	}
	// Reuse the original finite Group validation. No parallel field/guard,
	// birth identity, native anyenc or inline text parser is introduced here.
	if err := validateEditorLifecycleGroup(scope, input.Group, limits); err != nil {
		return err
	}
	b := input.Baseline
	if !validID(b.SeedActivationCID) || b.SeedActivationCID == input.Group.Epoch || b.SeedActivationCID == scope.ObjectID ||
		!nativeDigest(b.SeedSHA256) || !nativeDigest(b.ProjectionSHA256) ||
		len(b.NativeParents) == 0 || len(b.NativeParents) > limits.Parents || !validID(b.AnchorID) ||
		!validID(b.Selection.BlockID) || !validID(b.Selection.StateWriter) || !nativeDigest(b.Selection.ContentSHA256) ||
		b.Selection.StartUTF16 < 0 || b.Selection.StartUTF16 > TorahQuoteTextBytes || b.Selection.LengthUTF16 < 0 ||
		b.Selection.LengthUTF16 > TorahQuoteTextBytes-b.Selection.StartUTF16 {
		return ErrTorahQuoteInput
	}
	if b.Placement != TorahQuoteBeforeTarget && b.Placement != TorahQuoteAfterLastVisible {
		return ErrTorahQuoteInput
	}
	for i, id := range b.NativeParents {
		if !validID(id) || (i > 0 && b.NativeParents[i-1] >= id) {
			return ErrTorahQuoteInput
		}
	}
	anchor, selection := false, false
	for _, guard := range input.Group.Guards {
		if !guard.Whole {
			return ErrTorahQuoteInput
		}
		if guard.ID == b.AnchorID {
			anchor = true
		}
		if guard.ID == b.Selection.BlockID && guard.StateWriter == b.Selection.StateWriter {
			selection = true
		}
	}
	if !anchor || !selection {
		return ErrTorahQuoteInput
	}
	sourceBytes, err := torahQuoteSourceSize(input.Source)
	if err != nil {
		return err
	}
	group, err := json.Marshal(input.Group) // Original Group has already been bounded.
	if err != nil {
		return err
	}
	charge := len(group) + 2*sourceBytes + 2*len(input.QuoteUTF8) + 4096
	for _, id := range b.NativeParents {
		charge += len(id) + 32
	}
	charge += len(b.SeedActivationCID) + len(b.AnchorID) + len(b.Selection.BlockID) + len(b.Selection.StateWriter)
	if charge > limits.GroupBytes {
		return ErrLimit
	}
	return nil
}

func torahQuoteDigest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func cloneTorahQuoteSource(source TorahQuoteSourceCapture) TorahQuoteSourceCapture {
	source.OriginalCarrier = bytes.Clone(source.OriginalCarrier)
	source.OriginalAnchorCapture = bytes.Clone(source.OriginalAnchorCapture)
	source.OriginalProviderRevision = bytes.Clone(source.OriginalProviderRevision)
	if source.Annotation != nil {
		a := *source.Annotation
		a.OriginalEnvelope = bytes.Clone(a.OriginalEnvelope)
		a.OriginalAliases = bytes.Clone(a.OriginalAliases)
		a.OriginalCloudKitRecord = bytes.Clone(a.OriginalCloudKitRecord)
		source.Annotation = &a
	}
	return source
}

// OwnTorahQuoteSourceCapture validates the original finite source DATA grammar
// before copying provider-owned slices. It does not parse the external carrier
// or certify provider identity, aliases, source currentness, or native authority.
func OwnTorahQuoteSourceCapture(source TorahQuoteSourceCapture) (TorahQuoteSourceCapture,error) {
    if _,err:=torahQuoteSourceSize(source);err!=nil{return TorahQuoteSourceCapture{},err}
    return cloneTorahQuoteSource(source),nil
}
