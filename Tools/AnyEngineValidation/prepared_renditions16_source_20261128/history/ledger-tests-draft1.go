package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"path/filepath"
	"strings"
	"testing"

	"github.com/ipfs/go-cid"
	"github.com/stretchr/testify/require"
)

// These private-ledger controls deliberately use opaque envelope bytes.
// They prove no signature, current carrier, ACL or native publication.
func renditionLedgerOriginal(t *testing.T, s *Store) *InlineFile {
	t.Helper()
	body := []byte("opaque original for private-ledger identity")
	spec := InlineFileSpec{OwnerObjectID: "native-owner", Name: "original", Mime: "",
		Content: body, ContentSHA256: Digest(body)}
	raw, err := json.Marshal(spec)
	require.NoError(t, err)
	binding := Binding{StoreID: s.Identity().StoreID, AccountID: s.Identity().AccountID, SpaceID: s.Identity().SpaceID,
		PlanID: strings.Repeat("a", 64), PlanSHA256: strings.Repeat("b", 64),
		IntentID: Digest([]byte("ledger/original")), SourceKey: "ledger/original"}
	fp, err := s.InlineFileFingerprint(binding, raw, raw)
	require.NoError(t, err)
	e := &InlineFile{Prepared: Prepared{Binding: binding, Fingerprint: fp, Kind: InlineFileKind, Stage: "inline-file",
		ObjectID: "payloads-carrier", ChangeID: "original-change", Raw: []byte("opaque original envelope"),
		Spec: raw, SourceSpec: raw, SpecSHA256: Digest(raw), Payload: []byte("opaque original payload"),
		Timestamp: 1, RecordIDs: []string{"original-file"},
		Dependencies: map[string][]string{"native-owner": {"owner-head"}, "payloads-carrier": {"carrier-root"}}},
		RootRaw: []byte("opaque carrier root"), OwnerObjectID: spec.OwnerObjectID,
		ReadKeyID: "read-key", ACLHeadID: "acl-head", ContentSHA256: spec.ContentSHA256, Size: int64(len(body))}
	e, err = s.ReserveInlineFile(context.Background(), e)
	require.NoError(t, err)
	return e
}

func renditionLedgerInput(t *testing.T, s *Store, original *InlineFile, source, tag string, body []byte) (Prepared, RenditionSpec) {
	t.Helper()
	spec := RenditionSpec{OwnerObjectID: original.OwnerObjectID,
		Original: RenditionOriginal{Kind: original.Kind, IntentID: original.Binding.IntentID,
			Fingerprint: original.Fingerprint, FileID: original.RecordIDs[0],
			SourceKey: original.Binding.SourceKey, SpecSHA256: original.SpecSHA256},
		Variant: tag, Name: tag, Mime: "image/jpeg", Size: int64(len(body)), ContentSHA256: Digest(body)}
	raw, err := json.Marshal(spec)
	require.NoError(t, err)
	binding := original.Binding
	binding.IntentID, binding.SourceKey = Digest([]byte(source)), source
	fp, err := s.RenditionFingerprint(binding, raw, raw)
	require.NoError(t, err)
	return Prepared{Binding: binding, Fingerprint: fp, Spec: raw, SourceSpec: raw, SpecSHA256: Digest(raw)}, spec
}

func renditionLedgerEnvelope(t *testing.T, draft *RenditionDraft, spec RenditionSpec, body []byte) *Rendition {
	t.Helper()
	e := &Rendition{Prepared: draft.Prepared, RootRaw: []byte("opaque carrier root"),
		OwnerObjectID: spec.OwnerObjectID, OriginalFileID: spec.Original.FileID, Variant: spec.Variant,
		ReadKeyID: "read-key", ACLHeadID: "acl-head", ContentSHA256: spec.ContentSHA256, Size: spec.Size}
	e.Stage, e.ObjectID, e.ChangeID = "file-rendition", "payloads-carrier", "first-rendition-change"
	e.Raw, e.Payload, e.Timestamp = []byte("first opaque signed envelope"), []byte("opaque sealed payload"), 2
	e.RecordIDs = []string{"rendition-file"}
	e.Dependencies = map[string][]string{e.OwnerObjectID: {"owner-head"}, e.ObjectID: {"original-change"}}
	if spec.Size < 4096 {
		e.InlineContent = bytes.Clone(body)
	} else {
		root, err := (cid.Prefix{Version: 1, Codec: cid.Raw, MhType: 0x12, MhLength: 32}).Sum([]byte("synthetic content root"))
		require.NoError(t, err)
		e.Staged = &FilePayload{RootCID: root.String(), Key: bytes.Clone(draft.Key), Size: spec.Size,
			SHA256: spec.ContentSHA256, IntentID: draft.Binding.IntentID, Fingerprint: draft.Fingerprint}
	}
	return e
}

func TestPreparedRenditionLedgerLostAckRestartKeepsFirstKeyAndEnvelope(t *testing.T) {
	for _, size := range []int{0, 4095, 4096} {
		t.Run(string(rune('a'+size%26)), func(t *testing.T) {
			ctx := context.Background()
			path := filepath.Join(t.TempDir(), "ledger.db")
			db, s := openTestStore(t, path)
			original := renditionLedgerOriginal(t, s)
			body := bytes.Repeat([]byte{0x6a}, size)
			input, spec := renditionLedgerInput(t, s, original, "ledger/rendition/one", "small", body)
			draft, err := s.ReserveRenditionDraft(ctx, input)
			require.NoError(t, err)
			if size < 4096 { require.Empty(t, draft.Key) } else { require.Len(t, draft.Key, 32) }
			first, err := s.ReserveRendition(ctx, renditionLedgerEnvelope(t, draft, spec, body))
			require.NoError(t, err)
			require.NoError(t, db.Close())
			db, reopened := openTestStore(t, path)
			defer db.Close()
			require.Equal(t, s.Identity(), reopened.Identity())
			retryDraft, err := reopened.ReserveRenditionDraft(ctx, input)
			require.NoError(t, err)
			require.Equal(t, draft, retryDraft)
			proposed := renditionLedgerEnvelope(t, retryDraft, spec, body)
			proposed.Raw, proposed.ChangeID = []byte("new envelope must not replace first"), "different-change"
			recovered, err := reopened.ReserveRendition(ctx, proposed)
			require.NoError(t, err)
			require.Equal(t, first, recovered)
			loaded, err := reopened.LoadRendition(ctx, input.Binding.IntentID)
			require.NoError(t, err)
			require.Equal(t, first, loaded)
		})
	}
}

func TestPreparedRenditionLedgerRejectsForeignOriginalAndSamePlanDrift(t *testing.T) {
	db, s := openTestStore(t, filepath.Join(t.TempDir(), "ledger.db"))
	defer db.Close()
	original := renditionLedgerOriginal(t, s)
	input, spec := renditionLedgerInput(t, s, original, "ledger/rendition/refusal", "large", []byte("data"))
	tests := []struct { name string; change func(*Binding, *RenditionSpec); want error }{
		{"account", func(b *Binding, _ *RenditionSpec) { b.AccountID = "foreign" }, ErrScope},
		{"space", func(b *Binding, _ *RenditionSpec) { b.SpaceID = "foreign" }, ErrScope},
		{"store", func(b *Binding, _ *RenditionSpec) { b.StoreID = strings.Repeat("0", 64) }, ErrScope},
		{"plan", func(b *Binding, _ *RenditionSpec) { b.PlanID = strings.Repeat("d", 64) }, ErrCollision},
		{"plan-hash", func(b *Binding, _ *RenditionSpec) { b.PlanSHA256 = strings.Repeat("d", 64) }, ErrCollision},
		{"owner", func(_ *Binding, s *RenditionSpec) { s.OwnerObjectID = "foreign" }, ErrCollision},
		{"file", func(_ *Binding, s *RenditionSpec) { s.Original.FileID = "foreign" }, ErrCollision},
		{"source", func(_ *Binding, s *RenditionSpec) { s.Original.SourceKey = "foreign" }, ErrCollision},
		{"source-digest", func(_ *Binding, s *RenditionSpec) { s.Original.SpecSHA256 = strings.Repeat("0", 64) }, ErrCollision},
		{"fingerprint", func(_ *Binding, s *RenditionSpec) { s.Original.Fingerprint = strings.Repeat("0", 64) }, ErrCollision},
		{"self-intent", func(b *Binding, s *RenditionSpec) { b.IntentID = s.Original.IntentID }, ErrScope},
		{"rendition-parent", func(_ *Binding, s *RenditionSpec) { s.Original.Kind = RenditionKind }, ErrScope},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			binding, changed := input.Binding, spec
			test.change(&binding, &changed)
			_, err := s.LoadRenditionOriginal(context.Background(), binding, changed)
			require.ErrorIs(t, err, test.want)
		})
	}
	joined, err := s.LoadRenditionOriginal(context.Background(), input.Binding, spec)
	require.NoError(t, err)
	require.Equal(t, original, joined.Inline)
	require.Nil(t, joined.File)
	_, err = s.LoadRenditionDraft(context.Background(), input.Binding.IntentID)
	require.ErrorIs(t, err, ErrNotFound)
}

func TestPreparedRenditionLedgerTagClaimIsLocalAndImmutable(t *testing.T) {
	db, s := openTestStore(t, filepath.Join(t.TempDir(), "ledger.db"))
	defer db.Close()
	original := renditionLedgerOriginal(t, s)
	body := []byte("same payload values are permitted at different tags")
	first, _ := renditionLedgerInput(t, s, original, "ledger/tag/first", "small", body)
	draft, err := s.ReserveRenditionDraft(context.Background(), first)
	require.NoError(t, err)
	other, _ := renditionLedgerInput(t, s, original, "ledger/tag/other", "small", body)
	_, err = s.ReserveRenditionDraft(context.Background(), other)
	require.ErrorIs(t, err, ErrCollision)
	_, err = s.LoadRenditionDraft(context.Background(), other.Binding.IntentID)
	require.ErrorIs(t, err, ErrNotFound, "failed tag claim rolls back the unused intent")
	distinct, _ := renditionLedgerInput(t, s, original, "ledger/tag/other", "large", body)
	_, err = s.ReserveRenditionDraft(context.Background(), distinct)
	require.NoError(t, err, "the rolled-back ID may name a distinct exact tag")
	retry, err := s.ReserveRenditionDraft(context.Background(), first)
	require.NoError(t, err)
	require.Equal(t, draft, retry)
	// No private claim above is asserted to inspect synchronized rows or ACL.
}

func TestPreparedRenditionLedgerEveryRetryRequiresDurabilityBarrier(t *testing.T) {
	ctx := context.Background()
	db, normal := openTestStore(t, filepath.Join(t.TempDir(), "ledger.db"))
	defer db.Close()
	original := renditionLedgerOriginal(t, normal)
	input, spec := renditionLedgerInput(t, normal, original, "ledger/durability/one", "large", bytes.Repeat([]byte{7}, 4096))
	failedDB := &failingCheckpointDB{DB: db}
	failed, err := Open(ctx, failedDB, normal.Identity().AccountID, normal.Identity().SpaceID)
	require.NoError(t, err)
	_, err = failed.ReserveRenditionDraft(ctx, input)
	require.ErrorContains(t, err, "rendition draft durability")
	held, err := failed.LoadRenditionDraft(ctx, input.Binding.IntentID)
	require.NoError(t, err, "logical retention is not append admission")
	_, err = failed.ReserveRenditionDraft(ctx, input)
	require.ErrorContains(t, err, "rendition draft durability")
	require.Equal(t, 2, failedDB.calls)
	retried, err := normal.ReserveRenditionDraft(ctx, input)
	require.NoError(t, err)
	require.Equal(t, held, retried)
	body := bytes.Repeat([]byte{7}, 4096)
	proposed := renditionLedgerEnvelope(t, retried, spec, body)
	_, err = failed.ReserveRendition(ctx, proposed)
	require.ErrorContains(t, err, "rendition prepared durability")
	retained, err := failed.LoadRendition(ctx, input.Binding.IntentID)
	require.NoError(t, err)
	_, err = failed.ReserveRendition(ctx, proposed)
	require.ErrorContains(t, err, "rendition prepared durability")
	require.Equal(t, 4, failedDB.calls)
	accepted, err := normal.ReserveRendition(ctx, proposed)
	require.NoError(t, err)
	require.Equal(t, retained, accepted)
	require.NoError(t, normal.EnsureDurable(ctx))
	require.False(t, errors.Is(err, ErrRenditionAmbiguous), "ledger durability is separate from observed native ambiguity")
}
