package crdt

import (
	"bytes"
	"context"
	"errors"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-store/v2/query"
)

// These are real database transaction controls with detached small data.
// They do not mint a native signature, verified author, ACL or activation.
func activationReplayStorageRecord() StructuralActivationReplayRecord {
	payload := []byte("detached bounded signed-payload placeholder")
	return StructuralActivationReplayRecord{
		Contract: StructuralActivationReplayContract, SpaceID: "space", ObjectID: "object",
		AuthorAccountID: "author", ChangeID: "activation",
		OperationID: structuralProjectionSHA([]byte("operation")),
		SeedSHA256: structuralProjectionSHA([]byte("seed")),
		RawSHA256: structuralProjectionSHA([]byte("encrypted-envelope")),
		PayloadSHA256: structuralProjectionSHA(payload),
		NativeParents: []string{"object"}, CoveredInputIDs: []string{"object"},
		Payload: payload,
	}
}

func TestStructuralActivationReplayStorageAtomicColdObservation(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	record := activationReplayStorageRecord()
	observation, err := f.controller.CommitStructuralActivationReplay(ctx, record, 7)
	if err != nil { t.Fatal(err) }
	if observation == nil || observation.ProjectionQualified || observation.MaxAddSeq != 7 {
		t.Fatal("control observation was promoted or lost its local position")
	}
	add, apply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
	if err != nil || add != 7 || apply != 0 || f.controller.maxApplySeq != 0 {
		t.Fatalf("record and replay metadata did not commit together: %v", err)
	}
	// Caller mutations cannot change the stored canonical body.
	record.Payload[0] ^= 1
	if err := f.controller.CloseOwnedCollections(); err != nil { t.Fatal(err) }
	f.controller = nil
	if err := f.db.Close(); err != nil { t.Fatal(err) }
	f.db = nil
	f.open(t)
	cold, err := f.controller.ReadStructuralActivationReplay(ctx)
	if err != nil { t.Fatal(err) }
	expected := activationReplayStorageRecord()
	if cold == nil || cold.ProjectionQualified || cold.MaxAddSeq != 7 ||
		cold.Record.PayloadSHA256 != expected.PayloadSHA256 || !bytes.Equal(cold.Record.Payload, expected.Payload) ||
		f.controller.MaxAddSeq() != 7 {
		t.Fatal("cold controller did not retain the complete control observation")
	}
	again, err := f.controller.CommitStructuralActivationReplay(ctx, expected, 7)
	if err != nil || again == nil || again.MaxAddSeq != 7 { t.Fatalf("exact observation retry failed: %v", err) }
	later := projectionChange("ordinary-later", 9)
	later.Records = []RecordChange{{Id: "later-row", Upsert: true, Ops: []Op{{
		Type: OpSet, Payload: anyenc.MustParseJson("{\"text\":\"ordinary later row\"}"),
	}}}}
	if err := f.controller.ApplyChange(ctx, later); err != nil { t.Fatal(err) }
	again, err = f.controller.CommitStructuralActivationReplay(ctx, expected, 7)
	if err != nil || again == nil || again.MaxAddSeq != 7 || f.controller.MaxAddSeq() != 9 {
		t.Fatal("idempotent control observation captured unrelated later replay progress")
	}
	if f.controller.HasDataset("pinkha_structural_activation") {
		t.Fatal("private control observation must not install an ordinary dataset writer")
	}
}

type activationReplayMetaFault struct {
	anystore.Collection
	failure error
	afterWrites int
}
func (c *activationReplayMetaFault) UpsertId(ctx context.Context, id any,
	mod query.Modifier) (anystore.ModifyResult, error) {
	result, err := c.Collection.UpsertId(ctx, id, mod)
	if err != nil { return result, err }
	c.afterWrites++
	if c.failure != nil { return result, c.failure }
	return result, nil
}

func TestStructuralActivationReplayStorageMetadataFailureRollsBack(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	original := f.controller.metaColl
	failure := errors.New("fixture: metadata failed after its actual transactional write")
	fault := &activationReplayMetaFault{Collection: original, failure: failure}
	f.controller.metaColl = fault
	got, err := f.controller.CommitStructuralActivationReplay(ctx, activationReplayStorageRecord(), 9)
	if got != nil || !errors.Is(err, failure) || fault.afterWrites != 1 {
		t.Fatal("negative did not reach the real metadata write/refusal")
	}
	if f.controller.MaxAddSeq() != 0 || f.controller.maxApplySeq != 0 {
		t.Fatal("failed transaction advanced an in-memory mirror")
	}
	add, apply, _, err := LoadMeta(ctx, original, "object")
	if err != nil || add != 0 || apply != 0 { t.Fatal("metadata escaped rollback") }
	observed, readErr := f.controller.ReadStructuralActivationReplay(ctx)
	if observed != nil || readErr == nil { t.Fatal("control row escaped the same rollback") }
	fault.failure = nil
	committed, err := f.controller.CommitStructuralActivationReplay(ctx, activationReplayStorageRecord(), 9)
	if err != nil || committed == nil || committed.MaxAddSeq != 9 || fault.afterWrites != 2 {
		t.Fatalf("same data did not commit after explicit retry: %v", err)
	}
	add, apply, _, err = LoadMeta(ctx, original, "object")
	if err != nil || add != 9 || apply != 0 { t.Fatal("retry did not commit the exact original metadata") }
	f.controller.metaColl = original
}

func TestStructuralActivationReplayStorageRefusesCollisionAndAmbientTransaction(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	record := activationReplayStorageRecord()
	_, err := f.controller.CommitStructuralActivationReplay(ctx, record, 3)
	if err != nil { t.Fatal(err) }
	for _, mode := range []string{"author", "payload", "parents", "projection-claim"} {
		t.Run(mode, func(t *testing.T) {
			next := activationReplayStorageRecord()
			switch mode {
			case "author":
				next.AuthorAccountID = "different-historical-author"
			case "payload":
				next.Payload = []byte("different")
				next.PayloadSHA256 = structuralProjectionSHA(next.Payload)
			case "parents":
				next.NativeParents = []string{"different-parent"}
			case "projection-claim":
				next.Contract = "caller-claims-active-editor"
			}
			got, err := f.controller.CommitStructuralActivationReplay(ctx, next, 3)
			if got != nil || err == nil { t.Fatal("changed or invalid control body was accepted") }
			unchanged, err := f.controller.ReadStructuralActivationReplay(ctx)
			if err != nil || unchanged == nil || unchanged.MaxAddSeq != 3 || unchanged.ProjectionQualified ||
				unchanged.Record.PayloadSHA256 != record.PayloadSHA256 || unchanged.Record.AuthorAccountID != record.AuthorAccountID {
				t.Fatal("refusal changed the retained observation")
			}
		})
	}
	// Keep the immutable-body checks above independent of the local-position
	// guard; verify that distinct guard with the exact original body here.
	if got, err := f.controller.CommitStructuralActivationReplay(ctx, record, 4);
		got != nil || !errors.Is(err, ErrStructuralActivationReplayConflict) {
		t.Fatal("unchanged control body with a different native AddSeq was accepted")
	}
	tx, err := f.db.WriteTx(ctx)
	if err != nil { t.Fatal(err) }
	got, refusal := f.controller.CommitStructuralActivationReplay(tx.Context(), record, 4)
	if rollbackErr := tx.Rollback(); rollbackErr != nil { t.Fatal(rollbackErr) }
	if got != nil || !errors.Is(refusal, ErrStructuralProjectionTransaction) {
		t.Fatal("ambient savepoint was accepted as an owned outer commit")
	}
	canceled, cancel := context.WithCancel(ctx)
	cancel()
	got, refusal = f.controller.CommitStructuralActivationReplay(canceled, record, 4)
	if got != nil || !errors.Is(refusal, context.Canceled) { t.Fatal("canceled observation was accepted") }
	if f.controller.MaxAddSeq() != 3 { t.Fatal("refusal advanced the replay watermark") }
}
