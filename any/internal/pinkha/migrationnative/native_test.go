// Package migrationnative exercises the real SDK using the exact ordinary Any
// catalog plus retained v10 Pinkha claims. No fake native append/store is used.
package migrationnative

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"os"
	"regexp"
	"strconv"
	"strings"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/bin"
	"github.com/anyproto/any/internal/chat"
	"github.com/anyproto/any/internal/dataview"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/miniapp"
	"github.com/anyproto/any/internal/page"
	"github.com/anyproto/any/internal/pinkha/claims"
	"github.com/stretchr/testify/require"
)

type seedProvider struct{ account, device []byte }

func (p *seedProvider) AccountKey(context.Context) ([]byte, error) { return p.account, nil }
func (p *seedProvider) DeviceKey(context.Context) ([]byte, error)  { return p.device, nil }
func newSeeds(t *testing.T) *seedProvider {
	t.Helper()
	_, account, err := ed25519.GenerateKey(rand.Reader)
	require.NoError(t, err)
	_, device, err := ed25519.GenerateKey(rand.Reader)
	require.NoError(t, err)
	return &seedProvider{account: account, device: device}
}

// Same pinned SDK e2e/local.yml and dead-loopback rewrite as the upstream P2P
// fixture. No staging service, Docker daemon, or user's account is contacted.
func localNetwork(t *testing.T) []byte {
	t.Helper()
	yaml, err := os.ReadFile("testdata/local.yml")
	require.NoError(t, err)
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	require.NoError(t, err)
	port := listener.Addr().(*net.TCPAddr).Port
	require.NoError(t, listener.Close())
	return regexp.MustCompile(`127\.0\.0\.1:\d+`).ReplaceAll(yaml, []byte("127.0.0.1:"+strconv.Itoa(port)))
}

func nativeConfig(directory string, network []byte) config.Config {
	disabled := false
	return config.Config{Storage: config.Storage{DataDir: directory, Topology: config.StorageShared}, Network: config.Network{NodeConfYAML: network}, P2P: config.P2P{Enabled: &disabled},
		Types:       []handler.Type{dataview.NewType(), page.NewType()},
		Collections: []handler.Collection{miniapp.NewCollection(), bin.NewCollection()},
		Modules:     []handler.Module{editor.NewModule(), chat.NewModule(), claims.NewModule()}}
}

func nativeInput(t *testing.T, capabilities space.MigrationCapabilities, source string, spec any) space.MigrationInput {
	t.Helper()
	raw, err := json.Marshal(spec)
	require.NoError(t, err)
	digest := sha256.Sum256(raw)
	intent := sha256.Sum256([]byte(source))
	return space.MigrationInput{Contract: space.PreparedMigrationContract, StoreID: capabilities.StoreID, PlanID: strings.Repeat("a", 64), PlanSHA256: strings.Repeat("b", 64), IntentID: hex.EncodeToString(intent[:]), SourceKey: source, SpecSHA256: hex.EncodeToString(digest[:]), SourceSpec: raw}
}

func commitOf(input space.MigrationInput, prepared space.MigrationReceipt) space.MigrationCommit {
	return space.MigrationCommit{Contract: input.Contract, StoreID: input.StoreID, PlanID: input.PlanID, PlanSHA256: input.PlanSHA256, IntentID: input.IntentID, Fingerprint: prepared.Fingerprint}
}

func advanceObject(t *testing.T, ctx context.Context, native space.PreparedMigrationService, input space.MigrationInput, original space.MigrationReceipt, stage string) space.MigrationReceipt {
	t.Helper()
	result, err := native.CommitMigration(ctx, commitOf(input, original))
	require.NoError(t, err)
	require.Equal(t, stage, result.Stage)
	require.Equal(t, original.Fingerprint, result.Fingerprint, "object stages must retain the native operation fingerprint")
	require.Equal(t, original.SpecSHA256, result.SpecSHA256)
	require.Equal(t, original.ObjectID, result.ObjectID)
	return result
}

func TestPreparedMigrationProductionSDKRestartAndReadback(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	defer cancel()
	cfg, provider := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	var sdk *anysyncsdk.SDK
	open := func() {
		var err error
		sdk, err = anysyncsdk.Open(ctx, cfg, provider)
		require.NoError(t, err)
	}
	closeSDK := func() { require.NoError(t, sdk.Close()); sdk = nil }
	t.Cleanup(func() {
		if sdk != nil {
			_ = sdk.Close()
		}
	})
	open()
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "disposable prepared migration"})
	require.NoError(t, err)
	spaceID := sp.Id()
	native, ok := sp.Objects().(space.PreparedMigrationService)
	require.True(t, ok)
	capabilities, err := native.MigrationCapabilities(ctx)
	require.NoError(t, err)
	require.Equal(t, 0, capabilities.File)
	require.False(t, capabilities.NetworkVerified)
	opts := space.CreateObjectOpts{Type: "page", InitialProperties: map[string]map[string]any{"any": {"name": "migrated source page"}}}
	objectInput := nativeInput(t, capabilities, "source/object/one", map[string]any{"type": "page", "initialProperties": opts.InitialProperties})
	root, err := native.PrepareMigrationObject(ctx, objectInput, opts)
	require.NoError(t, err)
	require.Equal(t, "root-prepared", root.Stage)
	require.Equal(t, "prepared", root.Outcome)
	_, err = sp.Objects().Get(ctx, root.ObjectID)
	require.Error(t, err, "prepare must not create the root")
	closeSDK()

	// Real SDK/native and projection databases are closed and reopened under
	// the same native account/device. The first preparation reply is discarded.
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	capabilitiesAgain, err := native.MigrationCapabilities(ctx)
	require.NoError(t, err)
	require.Equal(t, capabilities, capabilitiesAgain)
	recoveredRoot, err := native.PrepareMigrationObject(ctx, objectInput, opts)
	require.NoError(t, err)
	require.Equal(t, root.ObjectID, recoveredRoot.ObjectID)
	require.Equal(t, root.Fingerprint, recoveredRoot.Fingerprint)
	rootCommitted := advanceObject(t, ctx, native, objectInput, recoveredRoot, "root-committed")
	require.Equal(t, "prepared", rootCommitted.Outcome)
	require.Equal(t, root.ChangeID, rootCommitted.ChangeID)
	closeSDK()
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	rootStatus, err := native.MigrationStatus(ctx, objectInput.IntentID)
	require.NoError(t, err)
	require.Equal(t, rootCommitted, rootStatus, "root-only reply loss must recover its same durable native stage")
	bootstrap := advanceObject(t, ctx, native, objectInput, root, "bootstrap-prepared")
	require.Equal(t, "prepared", bootstrap.Outcome)
	require.NotEqual(t, root.ChangeID, bootstrap.ChangeID)
	// Bootstrap signed bytes are now durable, but its record is not applied.
	rootOnly, err := sp.Objects().Get(ctx, root.ObjectID)
	require.NoError(t, err)
	require.Empty(t, rootOnly.GetString("any", "name"))
	closeSDK()
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	bootstrapStatus, err := native.MigrationStatus(ctx, objectInput.IntentID)
	require.NoError(t, err)
	require.Equal(t, bootstrap, bootstrapStatus, "bootstrap reservation must survive actual SDK/store restart")
	objectDone := advanceObject(t, ctx, native, objectInput, root, "complete")
	require.Equal(t, "complete", objectDone.Stage)
	require.Equal(t, "committed", objectDone.Outcome)
	require.Equal(t, bootstrap.ChangeID, objectDone.ChangeID)
	require.Equal(t, root.ObjectID, objectDone.ObjectID)
	require.Equal(t, []string{root.ObjectID}, objectDone.RecordIDs)
	closeSDK()
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	objectRecovered, err := native.CommitMigration(ctx, commitOf(objectInput, root))
	require.NoError(t, err)
	require.Equal(t, objectDone, objectRecovered, "complete bootstrap lost-ACK recovery must append no replacement")
	properties, err := sp.Properties().Get(ctx, root.ObjectID)
	require.NoError(t, err)
	require.Equal(t, "page", properties.GetString("any", "type"))
	require.Equal(t, "migrated source page", properties.GetString("any", "name"))

	blockSpec := map[string]any{"objectId": root.ObjectID, "dataset": "editor_blocks", "type": "paragraph", "text": "native migration פנחא", "nav": map[string]any{"parentId": "", "pos": "m"}}
	blockInput := nativeInput(t, capabilities, "source/block/one", blockSpec)
	block, err := editor.PrepareMigration(ctx, sp, blockInput, root.ObjectID, "editor_blocks", editor.CreateInput{Type: "paragraph", Text: "native migration פנחא", Pos: "m"})
	require.NoError(t, err)
	require.Equal(t, "block-prepared", block.Stage)
	require.Len(t, block.RecordIDs, 1)
	before, err := editor.List(ctx, sp, root.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Empty(t, before)
	closeSDK()
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	blockRecovered, err := native.MigrationStatus(ctx, blockInput.IntentID)
	require.NoError(t, err)
	require.Equal(t, block.ChangeID, blockRecovered.ChangeID)
	require.Equal(t, block.RecordIDs, blockRecovered.RecordIDs)
	blockDone, err := native.CommitMigration(ctx, commitOf(blockInput, blockRecovered))
	require.NoError(t, err)
	require.Equal(t, "committed", blockDone.Outcome)
	closeSDK()
	open()
	sp, err = sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	native = sp.Objects().(space.PreparedMigrationService)
	blockRetry, err := native.CommitMigration(ctx, commitOf(blockInput, blockRecovered))
	require.NoError(t, err)
	require.Equal(t, blockDone, blockRetry, "committed-before-ACK restart must preserve exact native IDs")
	blocks, err := editor.List(ctx, sp, root.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Len(t, blocks, 1)
	require.Equal(t, block.RecordIDs[0], blocks[0].Id)
	require.Equal(t, "native migration פנחא", blocks[0].Text)
	// The object's own bootstrap intent remains intact after its body is filled.
	objectRetry, err := native.CommitMigration(ctx, commitOf(objectInput, root))
	require.NoError(t, err)
	require.Equal(t, "committed", objectRetry.Outcome)
	require.Equal(t, objectDone.ChangeID, objectRetry.ChangeID)
	// A later block delete is an explicit terminal outcome, never a new create.
	_, err = editor.Delete(ctx, sp, root.ObjectID, "editor_blocks", block.RecordIDs[0])
	require.NoError(t, err)
	deleted, err := native.CommitMigration(ctx, commitOf(blockInput, block))
	require.NoError(t, err)
	require.Equal(t, "committed_deleted", deleted.Outcome)
	blocks, err = editor.List(ctx, sp, root.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Empty(t, blocks)
	closeSDK()
}
