package migrationnative

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"strings"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/config"
	sdkp2p "github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func renditionHash(body []byte) string {
	sum := sha256.Sum256(body)
	return hex.EncodeToString(sum[:])
}

func renditionOriginal(receipt space.MigrationReceipt, fileID string) space.MigrationRenditionOriginal {
	return space.MigrationRenditionOriginal{Kind: receipt.Kind, IntentID: receipt.IntentID,
		Fingerprint: receipt.Fingerprint, FileID: fileID, SourceKey: receipt.SourceKey, SpecSHA256: receipt.SpecSHA256}
}

func renditionSpec(owner string, original space.MigrationRenditionOriginal, tag string, body []byte) space.MigrationRenditionSpec {
	return space.MigrationRenditionSpec{OwnerObjectID: owner, Original: original, Variant: tag,
		Name: tag + "-שלום.bin", Mime: "image/jpeg", Size: int64(len(body)), ContentSHA256: renditionHash(body)}
}

func renditionInlineOriginal(t *testing.T, ctx context.Context, sp space.Space,
	capabilities space.MigrationCapabilities, owner, source string) space.MigrationInlineFileReceipt {
	t.Helper()
	native := sp.Files().(space.PreparedInlineFileService)
	spec := inlineSpec(owner, []byte("explicit native original"))
	input := nativeInput(t, capabilities, source, spec)
	prepared, err := native.PrepareMigrationInlineFile(ctx, input, spec)
	require.NoError(t, err)
	commit := commitOf(input, prepared.MigrationReceipt)
	if prepared.Stage == "file-prepared" {
		root, err := native.CommitMigrationInlineFile(ctx, commit)
		require.NoError(t, err)
		require.Equal(t, "file-root-committed", root.Stage)
	} else {
		require.Equal(t, "file-root-committed", prepared.Stage)
	}
	complete, err := native.CommitMigrationInlineFile(ctx, commit)
	require.NoError(t, err)
	require.Equal(t, "committed", complete.Outcome)
	require.Equal(t, "complete", complete.Stage)
	return complete
}

func readPreparedRendition(t *testing.T, ctx context.Context, sp space.Space,
	receipt space.MigrationRenditionReceipt, spec space.MigrationRenditionSpec, body []byte) {
	t.Helper()
	info, err := sp.Files().Get(ctx, receipt.FileID)
	require.NoError(t, err)
	require.Equal(t, spec.OwnerObjectID, info.ObjectId)
	require.Equal(t, spec.Original.FileID, info.VariantOf)
	require.Equal(t, space.Variant(spec.Variant), info.Variant)
	require.Equal(t, spec.Name, info.Name)
	require.Equal(t, spec.Mime, info.Mime)
	require.Equal(t, spec.Size, info.Size)
	require.Equal(t, spec.Size < 4096, info.Inline)
	require.True(t, info.Cached)
	require.Equal(t, info.Inline, receipt.Inline)
	require.Equal(t, info.RootCid, receipt.RootCID)
	require.False(t, receipt.NetworkVerified)
	require.True(t, receipt.LocalFileComplete)
	require.Equal(t, "committed", receipt.Outcome)
	require.Equal(t, "complete", receipt.Stage)
	require.Equal(t, space.PreparedRenditionContract, receipt.RenditionContract)
	require.Equal(t, spec.Original.IntentID, receipt.OriginalIntentID)
	require.Equal(t, spec.Original.FileID, receipt.OriginalFileID)
	// Positive unique-tag lookup exercises unchanged ordinary Open. The
	// migration's completion/status path itself never uses first-match Open.
	for _, target := range []struct{ id string; tag space.Variant }{
		{receipt.FileID, space.VariantOriginal}, {spec.Original.FileID, space.Variant(spec.Variant)},
	} {
		reader, err := sp.Files().Open(ctx, target.id, target.tag)
		require.NoError(t, err)
		actual, err := io.ReadAll(io.LimitReader(reader, spec.Size+1))
		require.NoError(t, err)
		require.NoError(t, reader.Close())
		require.Equal(t, body, actual)
		require.Equal(t, spec.ContentSHA256, renditionHash(actual))
	}
}

func TestPreparedRenditionNativeSamePlanRestartAndExactVariantReadback(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	cfg, seeds := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	var sdk *anysyncsdk.SDK
	var sp space.Space
	var native space.PreparedRenditionService
	spaceID := ""
	open := func() {
		var err error
		sdk, err = anysyncsdk.Open(ctx, cfg, seeds)
		require.NoError(t, err)
		if spaceID == "" {
			sp, err = sdk.Spaces().Create(ctx, space.CreateRequest{Name: "prepared exact renditions"})
			if err == nil {
				spaceID = sp.Id()
			}
		} else {
			sp, err = sdk.Spaces().Get(ctx, spaceID)
		}
		require.NoError(t, err)
		var ok bool
		native, ok = sp.Files().(space.PreparedRenditionService)
		require.True(t, ok)
	}
	closeSDK := func() { require.NoError(t, sdk.Close()); sdk = nil }
	t.Cleanup(func() { if sdk != nil { _ = sdk.Close() } })
	open()
	capabilities, err := sp.Objects().(space.PreparedMigrationService).MigrationCapabilities(ctx)
	require.NoError(t, err)
	owner, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	originalBody := bytes.Repeat([]byte{0x00, 0xff, 0x7f, 0x1a}, 1024)
	originalSpec := fullFileSpec(owner.ObjectID, originalBody)
	originalInput := nativeInput(t, capabilities, "rendition/restart/original", originalSpec)
	originalAPI := sp.Files().(space.PreparedFileService)
	original, err := originalAPI.PrepareMigrationFile(ctx, originalInput, originalSpec, bytes.NewReader(originalBody))
	require.NoError(t, err)
	require.Equal(t, "file-prepared", original.Stage)
	root, err := originalAPI.CommitMigrationFile(ctx, commitOf(originalInput, original.MigrationReceipt))
	require.NoError(t, err)
	require.Equal(t, "file-root-committed", root.Stage)
	original, err = originalAPI.CommitMigrationFile(ctx, commitOf(originalInput, original.MigrationReceipt))
	require.NoError(t, err)
	require.Equal(t, "committed", original.Outcome)
	require.True(t, original.LocalFileComplete)
	readFullFile(t, ctx, sp, original, originalSpec)

	bodies := [][]byte{bytes.Repeat([]byte{0x42, 0x00}, 4096), bytes.Repeat([]byte{0x31}, 4095),
		[]byte("{\"orientation\":6,\"source\":\"opaque EXIF bytes, not JPEG\"}")}
	tags := []string{"large", "small", "exif"}
	var saved []space.MigrationRenditionReceipt
	var inputs []space.MigrationInput
	var specs []space.MigrationRenditionSpec
	for index, tag := range tags {
		spec := renditionSpec(owner.ObjectID, renditionOriginal(original.MigrationReceipt, original.FileID), tag, bodies[index])
		input := nativeInput(t, capabilities, "rendition/restart/"+tag, spec)
		prepared, err := native.PrepareMigrationRendition(ctx, input, spec, bytes.NewReader(bodies[index]))
		require.NoError(t, err)
		require.Equal(t, "rendition-prepared", prepared.Stage)
		require.Equal(t, "prepared", prepared.Outcome)
		require.Equal(t, original.ObjectID, prepared.ObjectID, "the existing deterministic carrier is reused")
		require.NotEqual(t, original.FileID, prepared.FileID)
		require.False(t, prepared.LocalFileComplete)
		_, err = sp.Files().Get(ctx, prepared.FileID)
		require.Error(t, err, "preparation must not materialize a rendition")
		if index == 0 {
			closeSDK()
			open()
			retry, err := native.PrepareMigrationRendition(ctx, input, spec, nil)
			require.NoError(t, err)
			require.Equal(t, prepared, retry, "lost prepare ACK keeps exact key, signed CID and file ID")
		}
		done, err := native.CommitMigrationRendition(ctx, commitOf(input, prepared.MigrationReceipt))
		require.NoError(t, err)
		require.Equal(t, prepared.ChangeID, done.ChangeID)
		require.Equal(t, prepared.RecordIDs, done.RecordIDs)
		require.Equal(t, prepared.RootCID, done.RootCID)
		require.Equal(t, prepared.Fingerprint, done.Fingerprint)
		readPreparedRendition(t, ctx, sp, done, spec, bodies[index])
		saved, inputs, specs = append(saved, done), append(inputs, input), append(specs, spec)
	}
	closeSDK()
	open()
	for index, expected := range saved {
		got, err := native.MigrationRenditionStatus(ctx, expected.IntentID)
		require.NoError(t, err)
		require.Equal(t, expected, got)
		got, err = native.CommitMigrationRendition(ctx, commitOf(inputs[index], expected.MigrationReceipt))
		require.NoError(t, err)
		require.Equal(t, expected, got, "discarded commit ACK may not allocate or append a replacement")
		readPreparedRendition(t, ctx, sp, got, specs[index], bodies[index])
	}
	stats, err := sp.Files().Stats(ctx)
	require.NoError(t, err)
	require.Equal(t, 4, stats.Total, "one original plus three exact tagged renditions")
	currentOriginal, err := sp.Files().(space.PreparedFileService).MigrationFileStatus(ctx, original.IntentID)
	require.NoError(t, err)
	require.Equal(t, original, currentOriginal, "variant appends preserve the original prepared contract")
	t.Log("rendition_native exact_original_plan=true actual_sdk_reopens=2 full_and_inline=true opaque_exif_image_mime=true native_image_type=false network_verified=false")
}

func TestPreparedRenditionNativeOriginalBindingBodyAndPendingOwnerRefusals(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t))
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "rendition strict original"})
	require.NoError(t, err)
	capabilities, err := sp.Objects().(space.PreparedMigrationService).MigrationCapabilities(ctx)
	require.NoError(t, err)
	owner, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	other, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	original := renditionInlineOriginal(t, ctx, sp, capabilities, owner.ObjectID, "rendition/refusal/original")
	native := sp.Files().(space.PreparedRenditionService)
	body := []byte("exact opaque rendition")
	base := renditionSpec(owner.ObjectID, renditionOriginal(original.MigrationReceipt, original.FileID), "small", body)
	tests := []struct {
		name string
		change func(*space.MigrationInput, *space.MigrationRenditionSpec)
		want error
	}{
		{"fingerprint", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Original.Fingerprint = strings.Repeat("0", 64) }, space.ErrMigrationCollision},
		{"source-digest", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Original.SpecSHA256 = strings.Repeat("0", 64) }, space.ErrMigrationCollision},
		{"source-key", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Original.SourceKey += "/foreign" }, space.ErrMigrationCollision},
		{"file-id", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Original.FileID += "foreign" }, space.ErrMigrationCollision},
		{"owner", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.OwnerObjectID = other.ObjectID }, space.ErrMigrationCollision},
		{"plan", func(i *space.MigrationInput, _ *space.MigrationRenditionSpec) { i.PlanID = strings.Repeat("c", 64) }, space.ErrMigrationCollision},
		{"plan-hash", func(i *space.MigrationInput, _ *space.MigrationRenditionSpec) { i.PlanSHA256 = strings.Repeat("c", 64) }, space.ErrMigrationCollision},
		{"store", func(i *space.MigrationInput, _ *space.MigrationRenditionSpec) { i.StoreID = strings.Repeat("0", 64) }, space.ErrMigrationScope},
		{"rendition-as-original", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Original.Kind = "fileRenditionV1" }, space.ErrMigrationScope},
		{"original-tag", func(_ *space.MigrationInput, s *space.MigrationRenditionSpec) { s.Variant = "original" }, space.ErrMigrationScope},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			spec := base
			input := nativeInput(t, capabilities, "rendition/refusal/"+test.name, spec)
			test.change(&input, &spec)
			reader := &fullFileCountingReader{reader: bytes.NewReader(body)}
			_, err := native.PrepareMigrationRendition(ctx, input, spec, reader)
			require.ErrorIs(t, err, test.want)
			require.Zero(t, reader.n, "an invalid immutable original must be refused before any body read")
			_, err = native.MigrationRenditionStatus(ctx, input.IntentID)
			require.ErrorIs(t, err, space.ErrMigrationNotFound)
		})
	}
	badInput := nativeInput(t, capabilities, "rendition/refusal/body", base)
	_, err = native.PrepareMigrationRendition(ctx, badInput, base, bytes.NewReader([]byte("different")))
	require.ErrorIs(t, err, space.ErrMigrationFileContent)
	_, err = native.MigrationRenditionStatus(ctx, badInput.IntentID)
	require.ErrorIs(t, err, space.ErrMigrationNotFound)
	changed := base
	changed.Name = "changed after draft"
	changedInput := nativeInput(t, capabilities, badInput.SourceKey, changed)
	counter := &fullFileCountingReader{reader: bytes.NewReader(body)}
	_, err = native.PrepareMigrationRendition(ctx, changedInput, changed, counter)
	require.ErrorIs(t, err, space.ErrMigrationCollision)
	require.Zero(t, counter.n)
	prepared, err := native.PrepareMigrationRendition(ctx, badInput, base, bytes.NewReader(body))
	require.NoError(t, err)
	_, err = sp.Properties().Set(ctx, owner.ObjectID, "any", map[string]any{"name": "owner advanced"})
	require.NoError(t, err)
	obsolete, err := native.CommitMigrationRendition(ctx, commitOf(badInput, prepared.MigrationReceipt))
	require.NoError(t, err)
	require.Equal(t, "obsolete", obsolete.Outcome)
	_, err = sp.Files().Get(ctx, prepared.FileID)
	require.Error(t, err)
	cancelled, stop := context.WithCancel(ctx)
	stop()
	counter = &fullFileCountingReader{reader: bytes.NewReader(body)}
	_, err = native.PrepareMigrationRendition(cancelled, badInput, base, counter)
	require.ErrorIs(t, err, context.Canceled)
	require.Zero(t, counter.n)

	// A new tag can be prepared after the changed owner, but deleting its
	// original then makes the pending operation obsolete without resurrection.
	deletedSpec := base
	deletedSpec.Variant = "exif"
	deletedInput := nativeInput(t, capabilities, "rendition/refusal/deleted-original", deletedSpec)
	pending, err := native.PrepareMigrationRendition(ctx, deletedInput, deletedSpec, bytes.NewReader(body))
	require.NoError(t, err)
	require.NoError(t, sp.Files().Delete(ctx, original.FileID))
	deleted, err := native.CommitMigrationRendition(ctx, commitOf(deletedInput, pending.MigrationReceipt))
	require.NoError(t, err)
	require.Equal(t, "obsolete", deleted.Outcome)
	_, err = sp.Files().Get(ctx, pending.FileID)
	require.Error(t, err)
	_, err = sp.Files().Get(ctx, original.FileID)
	require.Error(t, err)
}

func TestPreparedRenditionNativeTagReservationAndObservedAmbiguity(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t))
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "rendition tag reservation"})
	require.NoError(t, err)
	capabilities, err := sp.Objects().(space.PreparedMigrationService).MigrationCapabilities(ctx)
	require.NoError(t, err)
	owner, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	original := renditionInlineOriginal(t, ctx, sp, capabilities, owner.ObjectID, "rendition/tag/original")
	native := sp.Files().(space.PreparedRenditionService)
	body := []byte("same bytes may occur under distinct tags")
	spec := renditionSpec(owner.ObjectID, renditionOriginal(original.MigrationReceipt, original.FileID), "small", body)
	input := nativeInput(t, capabilities, "rendition/tag/one", spec)
	first, err := native.PrepareMigrationRendition(ctx, input, spec, bytes.NewReader(body))
	require.NoError(t, err)
	otherInput := nativeInput(t, capabilities, "rendition/tag/other-intent", spec)
	reader := &fullFileCountingReader{reader: bytes.NewReader(body)}
	_, err = native.PrepareMigrationRendition(ctx, otherInput, spec, reader)
	require.ErrorIs(t, err, space.ErrMigrationCollision)
	require.Zero(t, reader.n)
	completed, err := native.CommitMigrationRendition(ctx, commitOf(input, first.MigrationReceipt))
	require.NoError(t, err)
	readPreparedRendition(t, ctx, sp, completed, spec, body)
	otherTag := spec
	otherTag.Variant = "large"
	secondInput := nativeInput(t, capabilities, "rendition/tag/other-tag", otherTag)
	second, err := native.PrepareMigrationRendition(ctx, secondInput, otherTag, bytes.NewReader(body))
	require.NoError(t, err)
	second, err = native.CommitMigrationRendition(ctx, commitOf(secondInput, second.MigrationReceipt))
	require.NoError(t, err)
	readPreparedRendition(t, ctx, sp, second, otherTag, body)

	// Ordinary Attach remains unchanged. It can introduce another row that
	// this device's migration reservation never owned.
	duplicate, err := sp.Files().Attach(ctx, owner.ObjectID, bytes.NewReader([]byte("ambiguous ordinary row")),
		space.AttachOpts{Name: "other", Variant: space.Variant(spec.Variant), VariantOf: original.FileID})
	require.NoError(t, err)
	require.NotEqual(t, completed.FileID, duplicate.FileId)
	_, err = native.MigrationRenditionStatus(ctx, input.IntentID)
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	_, err = native.CommitMigrationRendition(ctx, commitOf(input, first.MigrationReceipt))
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	_, err = native.PrepareMigrationRendition(ctx, input, spec, nil)
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	require.NoError(t, sp.Files().Delete(ctx, duplicate.FileId), "only an explicit ordinary action removes ambiguity")
	recovered, err := native.MigrationRenditionStatus(ctx, input.IntentID)
	require.NoError(t, err)
	require.Equal(t, completed, recovered, "resolved ambiguity recovers the exact original signed rendition")
	stats, err := sp.Files().Stats(ctx)
	require.NoError(t, err)
	require.Equal(t, 3, stats.Total)
}

func TestPreparedRenditionNativePeerIntroducedDuplicateRefusesCompletion(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	defer cancel()
	lan := &migrationLAN{peers: map[string]sdkp2p.Announcement{}, subs: map[int]func(sdkp2p.DiscoveredPeer){}}
	sdkp2p.SetDriverFactory(func() sdkp2p.Driver { return migrationLANDriver{lan} })
	t.Cleanup(func() { sdkp2p.SetDriverFactory(nil) })
	providerA := newSeeds(t)
	_, deviceB, err := ed25519.GenerateKey(rand.Reader)
	require.NoError(t, err)
	providerB := &seedProvider{account: providerA.account, device: deviceB}
	network := localNetwork(t)
	newConfig := func() config.Config { cfg := nativeConfig(t.TempDir(), network); cfg.P2P = config.P2P{}; return cfg }
	sdkA, err := anysyncsdk.Open(ctx, newConfig(), providerA)
	require.NoError(t, err)
	t.Cleanup(func() { _ = sdkA.Close() })
	spA, err := sdkA.Spaces().Create(ctx, space.CreateRequest{Name: "rendition two-device ambiguity"})
	require.NoError(t, err)
	capabilities, err := spA.Objects().(space.PreparedMigrationService).MigrationCapabilities(ctx)
	require.NoError(t, err)
	owner, err := space.CreateCurrentWriter(ctx, spA, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	original := renditionInlineOriginal(t, ctx, spA, capabilities, owner.ObjectID, "rendition/peer/original")
	nativeA := spA.Files().(space.PreparedRenditionService)
	body := []byte("original source small rendition")
	spec := renditionSpec(owner.ObjectID, renditionOriginal(original.MigrationReceipt, original.FileID), "small", body)
	input := nativeInput(t, capabilities, "rendition/peer/small", spec)
	first, err := nativeA.PrepareMigrationRendition(ctx, input, spec, bytes.NewReader(body))
	require.NoError(t, err)
	completed, err := nativeA.CommitMigrationRendition(ctx, commitOf(input, first.MigrationReceipt))
	require.NoError(t, err)
	readPreparedRendition(t, ctx, spA, completed, spec, body)

	sdkB, err := anysyncsdk.Open(ctx, newConfig(), providerB)
	require.NoError(t, err)
	t.Cleanup(func() { _ = sdkB.Close() })
	require.Equal(t, sdkA.Account().Id(), sdkB.Account().Id())
	require.NotEqual(t, sdkA.P2PStatus().PeerId, sdkB.P2PStatus().PeerId)
	require.True(t, waitMigration(ctx, 30*time.Second, func() bool {
		return len(sdkA.P2PStatus().Peers) > 0 && len(sdkB.P2PStatus().Peers) > 0
	}), "two real SDK/device stores must handshake")
	spaceID := spA.Id()
	require.True(t, waitMigration(ctx, 60*time.Second, func() bool {
		_ = sdkB.Spaces().SyncSpaceList(ctx)
		entries, err := sdkB.Spaces().List(ctx)
		if err != nil { return false }
		for _, entry := range entries { if entry.Id == spaceID { return true } }
		return false
	}), "the native Space must arrive through ordinary peer synchronization")
	var spB space.Space
	require.True(t, waitMigration(ctx, 30*time.Second, func() bool {
		spB, err = sdkB.Spaces().Get(ctx, spaceID)
		return err == nil
	}))
	require.True(t, waitMigration(ctx, 45*time.Second, func() bool {
		_ = spB.SyncHeads(ctx)
		origin, originErr := spB.Files().Get(ctx, original.FileID)
		row, rowErr := spB.Files().Get(ctx, completed.FileID)
		return originErr == nil && rowErr == nil && origin.ObjectId == owner.ObjectID &&
			row.VariantOf == original.FileID && row.Variant == space.Variant("small")
	}), "exact original and rendition rows must be materialized on the second SDK")
	// No private intent ledger is copied. B cannot pretend it owns A's
	// prepared original, but the unchanged ordinary API can add a sibling.
	_, err = spB.Files().(space.PreparedInlineFileService).MigrationInlineFileStatus(ctx, original.IntentID)
	require.ErrorIs(t, err, space.ErrMigrationNotFound)
	duplicate, err := spB.Files().Attach(ctx, owner.ObjectID, bytes.NewReader([]byte("peer duplicate")),
		space.AttachOpts{Name: "remote-small", Variant: space.Variant("small"), VariantOf: original.FileID})
	require.NoError(t, err)
	require.NotEqual(t, completed.FileID, duplicate.FileId)
	require.True(t, waitMigration(ctx, 45*time.Second, func() bool {
		_ = spA.SyncHeads(ctx)
		row, err := spA.Files().Get(ctx, duplicate.FileId)
		return err == nil && row.VariantOf == original.FileID && row.Variant == space.Variant("small")
	}), "the duplicate must reach A through real native incoming history, not a fixture row injection")
	_, err = nativeA.MigrationRenditionStatus(ctx, input.IntentID)
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	_, err = nativeA.CommitMigrationRendition(ctx, commitOf(input, first.MigrationReceipt))
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	_, err = nativeA.PrepareMigrationRendition(ctx, input, spec, nil)
	require.ErrorIs(t, err, space.ErrMigrationRenditionAmbiguous)
	own, err := spA.Files().Get(ctx, completed.FileID)
	require.NoError(t, err, "ambiguity must not remove or rewrite the selected row")
	require.Equal(t, spec.Name, own.Name)
	require.Equal(t, space.Variant("small"), own.Variant)
	for _, sdk := range []*anysyncsdk.SDK{sdkA, sdkB} {
		require.True(t, waitMigration(ctx, 15*time.Second, func() bool { return sdk.Spaces().Status(spaceID).LocalPeers >= 1 }))
		require.Zero(t, sdk.Spaces().Status(spaceID).NetworkPeers)
	}
	t.Log("rendition_duplicate real_devices=2 separate_stores_and_private_ledgers=true incoming_native_row=true first_match_receipt=false local_reservation_is_not_global_uniqueness=true")
}
