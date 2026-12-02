package structural

import (
	"bytes"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// These four methods exercise bounded DATA grammar and the SAME original fold.
// They reuse the original fixture/wholeGuard/ResolveRecordIds helpers. They do
// not supply signed envelopes, native topology, source-currentness, current ACL,
// journal authority, stored ACKs, database commits or HTTP/runtime acceptance.
func torahQuoteFixture(t *testing.T) (EditorLifecycleCheckpoint, TorahQuoteGroup) {
	t.Helper()
	base := fixture()
	base.Scope.Dataset = "editor_blocks"
	a := baseRow(t, base, "a")
	quote := cloneRow(a)
	quote.Fields["text"] = Field{true, []byte("שלום 😀 \"quote\""), "seed"}
	input := TorahQuoteGroup{
		Contract: TorahQuoteDataVersion, OperationID: strings.Repeat("1", 64),
		Baseline: TorahQuoteBaseline{
			SeedActivationCID: "seed", SeedSHA256: torahQuoteDigest([]byte("original seed DATA")),
			ProjectionSHA256: torahQuoteDigest([]byte("original projection DATA")),
			NativeParents:    []string{base.Activation}, Placement: TorahQuoteBeforeTarget, AnchorID: "a",
			Selection: TorahQuoteSelection{BlockID: "a", StateWriter: "seed",
				ContentSHA256: torahQuoteDigest(a.Fields["text"].Value), StartUTF16: 0, LengthUTF16: 1},
		},
		Group: Group{Epoch: base.Activation, Kind: Structural, Guards: []Guard{wholeGuard(a)},
			Births: []Birth{{Fields: values(quote)}}},
		QuoteBirth: 0, QuoteUTF8: bytes.Clone(quote.Fields["text"].Value), QuoteDirection: TorahQuoteDirectionNatural,
		Source: TorahQuoteSourceCapture{
			Contract: TorahQuoteSourceCaptureContract, ProviderID: "original-provider/מקור", Encoding: TorahQuoteOtzariaActionRef,
			OriginalCarrier:       []byte("{ \"backend\":\"otzaria\",\"workKey\":\"e\\u0301/מקור\",\"position\":{\"kind\":\"legacyLine\",\"value\":7},\"catalogRevision\":\"r1\",\"unknown\":{\"retain\":true} }"),
			OriginalAnchorCapture: []byte{0, 255, 1, 2}, OriginalProviderRevision: []byte("{ \"data\":\"r2\" }"),
		},
	}
	return EditorLifecycleCheckpoint{Version: EditorLifecycleDataVersion, Base: base}, input
}

func torahQuoteFixtureNode(t *testing.T, base EditorLifecycleCheckpoint, input TorahQuoteGroup, id string, prepared bool) NativeCausalNode {
	t.Helper()
	records, err := EncodeTorahQuoteRecords(base.Base.Scope, input, DefaultLimits())
	if err != nil {
		t.Fatalf("compound DATA fixture: %v", err)
	}
	change := crdt.Change{SpaceId: base.Base.Scope.SpaceID, ObjectId: base.Base.Scope.ObjectID, Dataset: base.Base.Scope.Dataset,
		ChangeId: id, PrevIds: append([]string(nil), input.Baseline.NativeParents...), Creator: "fixture-author", ACLHeadId: "fixture-acl",
		DataVersion: TorahQuoteDataVersion, Records: records}
	if !prepared {
		change.VersionId = crdt.VersionId("local-" + id)
		change.AddSeq = 1
	}
	node := causalFixtureNode(change)
	node.DataType = TorahQuoteNativeDataType
	return node
}

func torahQuoteFixtureV2(t *testing.T, base EditorLifecycleCheckpoint, group Group, id string, parents []string, prepared bool) NativeCausalNode {
	t.Helper()
	records, err := EncodeEditorLifecycleRecords(base.Base.Scope, group, DefaultLimits())
	if err != nil {
		t.Fatalf("original v2 DATA fixture: %v", err)
	}
	change := crdt.Change{SpaceId: base.Base.Scope.SpaceID, ObjectId: base.Base.Scope.ObjectID, Dataset: base.Base.Scope.Dataset,
		ChangeId: id, PrevIds: append([]string(nil), parents...), Creator: "fixture-author", ACLHeadId: "fixture-acl",
		DataVersion: EditorLifecycleDataVersion, Records: records}
	if !prepared {
		change.VersionId = crdt.VersionId("local-" + id)
		change.AddSeq = 1
	}
	node := causalFixtureNode(change)
	node.DataType = EditorLifecycleNativeDataType
	return node
}

func torahQuoteFixtureValidator(view NativeStateView) error {
	// A fixed deterministic DATA condition, not the original native editor's
	// semantic/authentication adapter. Unknown bytes must survive every clone.
	for _, row := range view.Rows {
		if field, found := row.Fields["future.opaque"]; found &&
			!bytes.Equal(field.Value, []byte{0, 255, 17}) {
			return ErrInput
		}
	}
	return nil
}

func torahQuoteFixtureBody(node NativeCausalNode, body []byte) NativeCausalNode {
	change := *node.Editor
	change.Records = append([]crdt.RecordChange(nil), change.Records...)
	change.Records[0].Ops = append([]crdt.Op(nil), change.Records[0].Ops...)
	var arena anyenc.Arena
	change.Records[0].Ops[0].Payload = arena.NewString(string(body))
	node.Editor = &change
	return node
}

func torahQuoteFixtureProjection(t *testing.T, base EditorLifecycleCheckpoint, heads []string, nodes ...NativeCausalNode) TorahQuoteProjection {
	t.Helper()
	out, err := ProjectTorahQuoteWindow(base, nodes, heads, DefaultLimits(), torahQuoteFixtureValidator)
	if err != nil {
		t.Fatalf("compound DATA fold: %v", err)
	}
	if out.PreparedCandidate || !out.Editor.Checked.FinalStateAccepted || !out.Editor.Checked.Projection.Provisional {
		t.Fatal("current DATA fold lost its explicit provisional distinction")
	}
	return out
}

func TestTorahQuoteCanonicalCarrierAndPreparedPositionData(t *testing.T) {
	base, input := torahQuoteFixture(t)
	input.Source.Annotation = &TorahQuoteAnnotationCapture{
		IdentityNamespace: "original/namespace/א", AnnotationUUID: "AAAAAAAA-BBBB-CCCC-DDDD-EEEEEEEEEEEE",
		OriginalEnvelope: []byte("{\n \"version\":999, \"unknown\":[1,2], \"snapshotSHA256\":\"annotation-only\"\n}"),
		OriginalAliases:  []byte("{ \"registered\":\"retained-original-alias\" }"), OriginalCloudKitRecord: []byte{3, 0, 255},
	}
	for _, tag := range []TorahQuoteSourceEncoding{TorahQuotePinkhaPayload, TorahQuoteOtzariaLocator, TorahQuoteOtzariaActionRef} {
		copy := input
		copy.Source.Encoding = tag
		node := torahQuoteFixtureNode(t, base, copy, "quote-current", false)
		decoded, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *node.Editor, DefaultLimits())
		if err != nil || !reflect.DeepEqual(decoded, copy) {
			t.Fatalf("original %s carrier bytes changed: %v", tag, err)
		}
		decoded.Source.OriginalCarrier[0] ^= 1
		again, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *node.Editor, DefaultLimits())
		if err != nil || !bytes.Equal(again.Source.OriginalCarrier, copy.Source.OriginalCarrier) {
			t.Fatal("decoded bytes alias the immutable native payload")
		}
	}
	node := torahQuoteFixtureNode(t, base, input, "quote-current", false)
	for _, direction := range []TorahQuoteDirection{TorahQuoteDirectionNatural, TorahQuoteDirectionLeftToRight, TorahQuoteDirectionRightToLeft} {
		copy := input
		copy.QuoteDirection = direction
		candidate := torahQuoteFixtureNode(t, base, copy, "direction", false)
		decoded, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *candidate.Editor, DefaultLimits())
		if err != nil || decoded.QuoteDirection != direction {
			t.Fatalf("original direction %s was not retained: %v", direction, err)
		}
		out := torahQuoteFixtureProjection(t, base, []string{candidate.ChangeID}, candidate)
		if out.Effects[0].QuoteDirection != direction {
			t.Fatal("historical effect dropped explicit direction")
		}
	}
	for _, direction := range []TorahQuoteDirection{"", "auto", "rtl", "lefttoright", "future"} {
		copy := input
		copy.QuoteDirection = direction
		if _, err := EncodeTorahQuoteRecords(base.Base.Scope, copy, DefaultLimits()); err == nil {
			t.Fatalf("unknown direction %q was accepted", direction)
		}
		// Bypass the encoder in this negative to exercise the closed decoder.
		body, _ := json.Marshal(copy)
		invalid := torahQuoteFixtureBody(node, body)
		if _, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *invalid.Editor, DefaultLimits()); err == nil {
			t.Fatalf("native decode accepted direction %q", direction)
		}
	}
	if _, err := ValidatePreparedTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *node.Editor, DefaultLimits()); err == nil {
		t.Fatal("positioned current input passed prepared admission")
	}
	prepared := torahQuoteFixtureNode(t, base, input, "quote-prepared", true)
	if _, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *prepared.Editor, DefaultLimits()); err == nil {
		t.Fatal("unpositioned prepared input passed current admission")
	}
	preview, batch, err := BuildPreparedTorahQuoteProjectionBatch(base, nil, []string{base.Base.Activation}, prepared, DefaultLimits(), torahQuoteFixtureValidator)
	if err != nil || !preview.PreparedCandidate || len(preview.Effects) != 1 || len(batch.Documents) == 0 {
		t.Fatalf("prepared DATA: %v", err)
	}
	if prepared.Editor.VersionId != "" || prepared.Editor.AddSeq != 0 {
		t.Fatal("preflight invented a native position")
	}
	if _, err = PreflightPreparedTorahQuoteWindow(base, nil, []string{"wrong-current-head"}, prepared, DefaultLimits(), torahQuoteFixtureValidator); err == nil {
		t.Fatal("prepared candidate rebound to a different frontier")
	}
	body, err := nativeString(node.Editor.Records[0], torahQuoteEventField, DefaultLimits().GroupBytes)
	if err != nil {
		t.Fatal(err)
	}
	for _, bad := range [][]byte{
		append([]byte("{\"Unknown\":1,"), body[1:]...),
		append([]byte("{\"Contract\":\"ignored duplicate\","), body[1:]...),
		append(bytes.Clone(body), []byte(" {}")...),
	} {
		forged := torahQuoteFixtureBody(node, bad)
		if _, err := ValidateTorahQuoteNativeChange(base.Base.Scope, base.Base.Activation, TorahQuoteNativeDataType, *forged.Editor, DefaultLimits()); err == nil {
			t.Fatal("noncanonical/unknown/duplicate compound fields were accepted")
		}
	}
	bad := input
	bad.QuoteUTF8 = []byte{0xff}
	if _, err := EncodeTorahQuoteRecords(base.Base.Scope, bad, DefaultLimits()); err == nil {
		t.Fatal("invalid UTF8 quote accepted")
	}
	bad = input
	bad.QuoteUTF8 = []byte{'x', 0}
	if _, err := EncodeTorahQuoteRecords(base.Base.Scope, bad, DefaultLimits()); err == nil {
		t.Fatal("NUL quote accepted")
	}
	bad = input
	bad.Source.OriginalCarrier = bytes.Repeat([]byte("x"), TorahQuoteSourceBytes+1)
	if _, err := EncodeTorahQuoteRecords(base.Base.Scope, bad, DefaultLimits()); !errors.Is(err, ErrLimit) {
		t.Fatalf("source byte limit: %v", err)
	}
	bad = input
	bad.Baseline.NativeParents = []string{"absent-native-parent"}
	missing := torahQuoteFixtureNode(t, base, bad, "missing", false)
	if _, err := ProjectTorahQuoteWindow(base, []NativeCausalNode{missing}, []string{missing.ChangeID}, DefaultLimits(), torahQuoteFixtureValidator); !errors.Is(err, ErrIncompleteNativeWindow) {
		t.Fatalf("incomplete native DATA closure: %v", err)
	}
	lowered := DefaultLimits()
	lowered.TotalBytes = 1
	out, err := ProjectTorahQuoteWindow(base, []NativeCausalNode{node}, []string{node.ChangeID}, lowered, torahQuoteFixtureValidator)
	if !errors.Is(err, ErrLimit) || len(out.Effects) != 0 || len(out.Editor.Checked.Projection.Rows) != 0 {
		t.Fatalf("overflow returned partial success: %v", err)
	}
}

func TestTorahQuoteOperationClosureDeduplicatesAndConflictsAtomically(t *testing.T) {
	base, input := torahQuoteFixture(t)
	a := torahQuoteFixtureNode(t, base, input, "quote-a", false)
	b := torahQuoteFixtureNode(t, base, input, "quote-b", false)
	b.Editor.VersionId = "other-local-position"
	b.Editor.AddSeq = 999
	b.Creator = a.Creator
	b.ACLHeadID = "later-valid-acl-DATA"
	b.Editor.ACLHeadId = b.ACLHeadID
	var expected []byte
	for _, nodes := range causalPermutations([]NativeCausalNode{a, b}) {
		out := torahQuoteFixtureProjection(t, base, []string{b.ChangeID, a.ChangeID}, nodes...)
		p := out.Editor.Checked.Projection
		outcome(t, p, a.ChangeID, Applied, "")
		outcome(t, p, b.ChangeID, Conflict, TorahQuoteDuplicate)
		if len(out.Effects) != 2 || len(p.Rows) != len(base.Base.Rows)+1 {
			t.Fatal("same intent created duplicate birth or hid its candidate")
		}
		if out.Effects[0].InputSHA256 != out.Effects[1].InputSHA256 || out.Effects[0].CurrentTargetState != TorahQuoteTargetActive || out.Effects[1].CurrentTargetState != TorahQuoteTargetUnborn {
			t.Fatal("same-intent identity/current whole outcome was conflated")
		}
		wire, _ := json.Marshal(out)
		if expected != nil && !bytes.Equal(wire, expected) {
			t.Fatal("delivery order or local positions changed the complete DATA projection")
		}
		expected = wire
	}
	changed := input
	changed.Source.OriginalCarrier = append(bytes.Clone(input.Source.OriginalCarrier), ' ')
	c := torahQuoteFixtureNode(t, base, changed, "quote-c", false)
	for _, nodes := range causalPermutations([]NativeCausalNode{a, b, c}) {
		out := torahQuoteFixtureProjection(t, base, []string{c.ChangeID, a.ChangeID, b.ChangeID}, nodes...)
		if len(out.Effects) != 3 || len(out.Editor.Checked.Projection.Rows) != len(base.Base.Rows) {
			t.Fatal("changed original bytes did not conflict as one whole operation")
		}
		for _, effect := range out.Effects {
			outcome(t, out.Editor.Checked.Projection, effect.ChangeID, Conflict, TorahQuoteOperationCollision)
			if effect.CurrentTargetState != TorahQuoteTargetUnborn {
				t.Fatal("collision retained a partial quote/association birth")
			}
		}
	}
	changedDirection := input
	changedDirection.QuoteDirection = TorahQuoteDirectionRightToLeft
	d := torahQuoteFixtureNode(t, base, changedDirection, "quote-different-direction", false)
	directed := torahQuoteFixtureProjection(t, base, []string{a.ChangeID, d.ChangeID}, a, d)
	if len(directed.Editor.Checked.Projection.Rows) != len(base.Base.Rows) || directed.Effects[0].InputSHA256 == directed.Effects[1].InputSHA256 {
		t.Fatal("direction was omitted from the immutable whole intent")
	}
	for _, effect := range directed.Effects {
		outcome(t, directed.Editor.Checked.Projection, effect.ChangeID, Conflict, TorahQuoteOperationCollision)
	}
	// An exact repeat of an actual CID is not a new candidate. Native closure
	// must de-duplicate storage itself; a repeated captured node is refused.
	if _, err := ProjectTorahQuoteWindow(base, []NativeCausalNode{a, a}, []string{a.ChangeID}, DefaultLimits(), torahQuoteFixtureValidator); !errors.Is(err, ErrCollision) {
		t.Fatalf("repeated actual node accepted: %v", err)
	}
}

func TestTorahQuoteMixedWindowOneBatchAndLegacyRefusal(t *testing.T) {
	base, input := torahQuoteFixture(t)
	ordinary := torahQuoteFixtureV2(t, base, edit(base.Base, baseRow(t, base.Base, "c"), "text", []byte("ordinary v2 edit")), "ordinary", []string{base.Base.Activation}, false)
	input.Baseline.NativeParents = []string{ordinary.ChangeID}
	quote := torahQuoteFixtureNode(t, base, input, "quote-after-ordinary", false)
	nodes := []NativeCausalNode{quote, ordinary}
	fold, batch, err := BuildTorahQuoteProjectionBatch(base, nodes, []string{quote.ChangeID}, DefaultLimits(), torahQuoteFixtureValidator)
	if err != nil {
		t.Fatal(err)
	}
	if len(fold.Effects) != 1 || !reflect.DeepEqual(projectedRow(t, fold.Editor.Checked.Projection, "a"), baseRow(t, base.Base, "a")) {
		t.Fatal("unrelated native/opaque row content changed")
	}
	ids, err := crdt.ResolveRecordIds(*quote.Editor)
	if err != nil || fold.Effects[0].FinalBlockID != ids[1] || fold.Effects[0].BirthOrdinal != 0 {
		t.Fatal("quote invented a native physical ID")
	}
	if !bytes.Equal(projectedRow(t, fold.Editor.Checked.Projection, ids[1]).Fields["future.opaque"].Value, []byte{0, 255, 17}) {
		t.Fatal("born row lost original unknown fields")
	}
	source, _ := json.Marshal(input.Source)
	if !bytes.Equal(fold.Effects[0].SourceCaptureBytes, source) || fold.Effects[0].SourceSHA256 != torahQuoteDigest(source) {
		t.Fatal("source bytes/digest detached from native effect")
	}
	checkpointBytes, _ := json.Marshal(base)
	if batch.CheckpointSHA256 != projectionDigest(checkpointBytes) {
		t.Fatal("compound invented a replacement checkpoint")
	}
	rows, effects, receipts := 0, 0, 0
	for _, cell := range batch.Documents {
		if cell.Kind == "row" && cell.ID == ids[1] {
			rows++
		}
		if cell.Kind == "receipt" && cell.ID == quote.ChangeID {
			receipts++
		}
		if cell.Kind == "outcome" && cell.ID == quote.ChangeID {
			var stored torahQuoteOutcomeCell
			if json.Unmarshal(cell.Body, &stored) != nil || stored.Contract != TorahQuoteDataVersion || !reflect.DeepEqual(stored.Effect, fold.Effects[0]) {
				t.Fatal("whole effect missing from original outcome cell")
			}
			effects++
		}
	}
	if rows != 1 || effects != 1 || receipts != 1 {
		t.Fatal("quote, association and original receipt do not share one complete batch")
	}
	for _, node := range []NativeCausalNode{quote, func() NativeCausalNode { n := quote; n.Editor = nil; return n }()} {
		if _, err := ProjectEditorLifecycleWindow(base, []NativeCausalNode{ordinary, node}, []string{quote.ChangeID}, DefaultLimits(), torahQuoteFixtureValidator); !errors.Is(err, ErrTorahQuoteUnsupported) {
			t.Fatalf("old v2 reader omitted compound effect: %v", err)
		}
	}
	next := torahQuoteFixtureV2(t, base, edit(base.Base, baseRow(t, base.Base, "a"), "text", []byte("next")), "prepared-v2", []string{quote.ChangeID}, true)
	if _, err := PreflightPreparedEditorLifecycleWindow(base, nodes, []string{quote.ChangeID}, next, DefaultLimits(), torahQuoteFixtureValidator); !errors.Is(err, ErrTorahQuoteUnsupported) {
		t.Fatalf("old v2 preflight omitted compound effect: %v", err)
	}
	if _, err := InverseEditorLifecycle(fold.Editor, quote.ChangeID, Undo); !errors.Is(err, ErrUnsupportedInverse) {
		t.Fatal("old v2 inverse facade accepted new effect grammar")
	}
}

func TestTorahQuoteWholeConflictPermanentAndUnsupportedInverse(t *testing.T) {
	base, input := torahQuoteFixture(t)
	quote := torahQuoteFixtureNode(t, base, input, "quote", false)
	concurrent := torahQuoteFixtureV2(t, base, edit(base.Base, baseRow(t, base.Base, "a"), "text", []byte("concurrent edit")), "edit", []string{base.Base.Activation}, false)
	for _, nodes := range causalPermutations([]NativeCausalNode{quote, concurrent}) {
		out := torahQuoteFixtureProjection(t, base, []string{quote.ChangeID, concurrent.ChangeID}, nodes...)
		outcome(t, out.Editor.Checked.Projection, quote.ChangeID, Conflict, ConcurrentEdit)
		if len(out.Editor.Checked.Projection.Rows) != len(base.Base.Rows) || out.Effects[0].CurrentTargetState != TorahQuoteTargetUnborn {
			t.Fatal("whole quote guard conflict published a partial effect")
		}
	}
	applied := torahQuoteFixtureProjection(t, base, []string{quote.ChangeID}, quote)
	// Even a correctly computed old row-only inverse cannot remove the new
	// association independently. The native extension must explicitly refuse.
	inverse, err := Inverse(applied.Editor.Checked.Projection, quote.ChangeID, Undo)
	if err != nil {
		t.Fatal(err)
	}
	undo := torahQuoteFixtureV2(t, base, inverse, "undo", []string{quote.ChangeID}, false)
	out := torahQuoteFixtureProjection(t, base, []string{undo.ChangeID}, quote, undo)
	outcome(t, out.Editor.Checked.Projection, undo.ChangeID, Conflict, TorahQuoteMutationUnsupported)
	if out.Effects[0].CurrentTargetState != TorahQuoteTargetActive {
		t.Fatal("unsupported inverse detached the association")
	}
	ids, _ := crdt.ResolveRecordIds(*quote.Editor)
	deletion := causalFixtureNode(legacy(base.Base, "permanent", []string{quote.ChangeID}, ids[1], true))
	out = torahQuoteFixtureProjection(t, base, []string{deletion.ChangeID}, quote, deletion)
	if out.Effects[0].CurrentOutcome.Status != Applied || out.Effects[0].CurrentTargetState != TorahQuoteTargetPermanent || !bytes.Equal(out.Effects[0].QuoteUTF8, input.QuoteUTF8) {
		t.Fatal("permanent native delete erased historical bytes or pretended active reachability")
	}
}
