//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"sync"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/object/acl/syncacl"
	"github.com/anyproto/any-sync/commonspace/spacestorage"

	"github.com/anyproto/anytype-heart/core/event"
	"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness"
	"github.com/anyproto/anytype-heart/metrics"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/anyproto/anytype-heart/space/spacecore"
	corenative "github.com/anyproto/anytype-heart/space/spacecore/storage"
)

// This acceptance-only fixture owns a fresh LocalOnly account. Creating and
// loading it is fixture setup, never a fallback inside the capture API. Raw
// native logs, wallet files, IDs and witness frames remain in the private root.
type loadedAccountFixture struct {
	service  *Service
	account  *model.Account
	space    *spacecore.AnySpace
	core     spacecore.SpaceCoreService
	provider corenative.ClientStorage
	ctx      context.Context
	cancel   context.CancelFunc
	mnemonic string
	token    string
	dir      string
	stopped  bool
}

func newLoadedAccountFixture(t *testing.T) *loadedAccountFixture {
	t.Helper()
	root := os.Getenv("PINKHA_LOADED_ACCOUNT_PRIVATE_ROOT")
	if root == "" || !filepath.IsAbs(root) {
		t.Fatal("an explicit private acceptance root is required")
	}
	physicalRoot, err := filepath.EvalSymlinks(root)
	if err != nil || physicalRoot != filepath.Clean(root) {
		t.Fatal("private root must be canonical and non-symlink")
	}
	info, err := os.Lstat(root)
	if err != nil || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 || info.Mode().Perm() != 0700 {
		t.Fatal("the acceptance root must be an existing private directory")
	}
	dir := filepath.Join(root, t.Name())
	if err := os.Mkdir(dir, 0700); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 180*time.Second)
	f := &loadedAccountFixture{service: New(), ctx: ctx, cancel: cancel, dir: dir}
	t.Cleanup(func() {
		// Stop retains the private fixture. No RemoveData/delete operation runs.
		if !f.stopped {
			if err := f.service.Stop(); err != nil {
				t.Errorf("owned application cleanup: %v", err)
			}
			f.stopped = true
		}
		cancel()
	})
	f.service.SetClientVersion("pinkha-local-witness-acceptance", "1.0.0")
	metrics.Service.SetPlatform("test")
	metrics.Service.SetStartVersion("1.0.0")
	metrics.Service.InitWithKeys(metrics.DefaultInHouseKey)
	f.service.SetEventSender(event.NewCallbackSender(func(*pb.Event) {}))
	mnemonic, _, err := f.service.WalletCreate(&pb.RpcWalletCreateRequest{RootPath: dir})
	if err != nil {
		t.Fatal("create owned wallet:", err)
	}
	f.mnemonic = mnemonic
	f.account, err = f.service.AccountCreate(ctx, &pb.RpcAccountCreateRequest{
		Name:      "Loaded witness acceptance",
		StorePath: dir, DisableLocalNetworkSync: true, NetworkMode: pb.RpcAccount_LocalOnly,
	})
	if err != nil {
		t.Fatal("create owned LocalOnly account:", err)
	}
	if f.account == nil || f.account.Id == "" || f.account.Info == nil || f.account.Info.AccountSpaceId == "" {
		t.Fatal("actual created account and personal Space identities are required")
	}
	actualApp := f.service.GetApp()
	if actualApp == nil {
		t.Fatal("actual account application is absent")
	}
	var ok bool
	f.core, ok = actualApp.Component(spacecore.CName).(spacecore.SpaceCoreService)
	if !ok {
		t.Fatal("actual Space component is absent")
	}
	f.provider, ok = actualApp.Component(spacestorage.CName).(corenative.ClientStorage)
	if !ok {
		t.Fatal("actual native provider is absent")
	}
	f.space, err = f.core.Get(ctx, f.account.Info.AccountSpaceId)
	if err != nil || f.space == nil {
		t.Fatal("fixture-only native Space loading failed:", err)
	}
	f.token = f.newFullSession(t)
	return f
}

func (f *loadedAccountFixture) newFullSession(t *testing.T) string {
	t.Helper()
	result, err := f.service.CreateSession(&pb.RpcWalletCreateSessionRequest{
		Auth: &pb.RpcWalletCreateSessionRequestAuthOfMnemonic{Mnemonic: f.mnemonic},
	})
	if err != nil || result == nil || result.Token == "" ||
		result.AccountId != f.account.Id || result.AccountScope != model.AccountAuth_Full {
		t.Fatal("actual mnemonic Full session failed:", err)
	}
	return result.Token
}

func (f *loadedAccountFixture) request() LoadedAccountWitnessRequest {
	return LoadedAccountWitnessRequest{
		AccountID: f.account.Id, SpaceID: f.space.Id(), Limits: localstorewitness.DefaultLimits(),
	}
}

func requireLoadedRefusal(t *testing.T, witness *LoadedAccountWitness, err, target error) {
	t.Helper()
	if witness != nil || !errors.Is(err, target) {
		t.Fatalf("expected no witness and fixed refusal %v, got witness=%t error=%v", target, witness != nil, err)
	}
}

func loadedFixtureHash(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func loadedFixtureWrite(t *testing.T, path string, raw []byte) {
	t.Helper()
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = f.Write(raw); err == nil {
		err = f.Sync()
	}
	err = errors.Join(err, f.Close())
	if err != nil {
		t.Fatal(err)
	}
}

func (f *loadedAccountFixture) preserve(t *testing.T, label string, witness *LoadedAccountWitness, observations map[string]any) {
	t.Helper()
	if witness == nil || witness.PrivateWitness() == nil {
		t.Fatal("actual native witness is required")
	}
	receipt, err := witness.Receipt()
	if err != nil {
		t.Fatal(err)
	}
	if !receipt.AccountSessionAuthorizedAtCapture || !receipt.NativeIdentityCensusRequired ||
		receipt.AccountSHA256 != loadedFixtureHash([]byte(f.account.Id)) ||
		receipt.HasNativeSourceAdmission || receipt.SemanticCompleteness || receipt.FilePayloadCompleteness ||
		receipt.PermitsDestinationWrites || receipt.Source.AccountSessionAuthorized ||
		!receipt.Source.AlreadyLoaded || !receipt.Source.ACLReadAuthorizedAtCapture ||
		receipt.Source.RemoteFreshnessEstablished || receipt.Source.SemanticCompleteness ||
		receipt.Source.FilePayloadCompleteness || receipt.Source.HasNativeSourceAdmission ||
		receipt.Source.PermitsDestinationWrites ||
		receipt.Source.Native.Authority != localstorewitness.NativeOwnedStoreAuthority ||
		receipt.Source.Native.HasNativeSourceAdmission || receipt.Source.Native.PermitsDestinationWrites {
		t.Fatal("narrow authority flags or actual account binding differ")
	}
	// Independent live expectation is copied under the actual ACL lease, then
	// compared to the already-detached native transaction join.
	lease, err := syncacl.TryAcquireNativeWitnessRead(f.ctx, f.space.Acl())
	if err != nil {
		t.Fatal(err)
	}
	held, snapshotErr := lease.Snapshot()
	closeErr := lease.Close()
	if err = errors.Join(snapshotErr, closeErr); err != nil {
		t.Fatal(err)
	}
	head, err := witness.PrivateWitness().NativeACLHead()
	if err != nil || head.SpaceID() != f.space.Id() || head.ACLID() != held.ACLID() ||
		head.HeadID() != held.HeadID() || head.HeadID() != held.LastRecordID() ||
		receipt.Source.ACLID_SHA256 != loadedFixtureHash([]byte(head.ACLID())) ||
		receipt.Source.ACLHeadSHA256 != loadedFixtureHash([]byte(head.HeadID())) {
		t.Fatal("actual held ACL and private captured head differ:", err)
	}
	path := filepath.Join(f.dir, label+".witness")
	out, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		t.Fatal(err)
	}
	err = witness.PrivateWitness().WritePrivate(out)
	if err == nil {
		err = out.Sync()
	}
	err = errors.Join(err, out.Close())
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	safe := struct {
		Protocol     string                      `json:"protocol"`
		Method       string                      `json:"method"`
		Label        string                      `json:"label"`
		FrameSHA256  string                      `json:"frameSHA256"`
		FrameBytes   int                         `json:"frameBytes"`
		Receipt      LoadedAccountWitnessReceipt `json:"receipt"`
		Observations map[string]any              `json:"observations"`
	}{"loaded-account-native-acceptance-v1", t.Name(), label, loadedFixtureHash(raw), len(raw), receipt, observations}
	jsonRaw, err := json.MarshalIndent(safe, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	loadedFixtureWrite(t, filepath.Join(f.dir, label+".json"), append(jsonRaw, '\n'))
	t.Logf("LOADED_ACCOUNT_NATIVE_OBSERVATION label=%s witness_sha256=%s frame_bytes=%d", label, receipt.Source.Native.WitnessSHA256, len(raw))
}

func (f *loadedAccountFixture) nativeIDs(t *testing.T) []string {
	t.Helper()
	ids, err := f.provider.AllSpaceIds()
	if err != nil {
		t.Fatal(err)
	}
	sort.Strings(ids)
	return ids
}

func (f *loadedAccountFixture) privateNote(t *testing.T, label string, data map[string]any) {
	t.Helper()
	raw, err := json.MarshalIndent(data, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	loadedFixtureWrite(t, filepath.Join(f.dir, label+".json"), append(raw, '\n'))
}

// The observer forwards the real context unchanged. It publishes only a copied
// function-name stack when native lockSpace asks for its actual Done channel.
// The fixture already holds that same gate. This is a test-only callsite
// observation, not a success injection or proof that a later closer has blocked.
type loadedWitnessGateObservation struct {
	Functions []string `json:"functions"`
}

type loadedWitnessGateContext struct {
	context.Context
	once    sync.Once
	reached chan loadedWitnessGateObservation
}

func (c *loadedWitnessGateContext) Done() <-chan struct{} {
	channel := c.Context.Done()
	var pcs [32]uintptr
	n := runtime.Callers(2, pcs[:])
	frames := runtime.CallersFrames(pcs[:n])
	names := make([]string, 0, n)
	for {
		frame, more := frames.Next()
		names = append(names, frame.Function)
		if !more {
			break
		}
	}
	required := []string{
		"github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage.(*storageService).lockSpace",
		"github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage.(*LocalSnapshotCapability).AcquireWitnessLease",
		"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness.CaptureNativeOwned",
		"github.com/anyproto/anytype-heart/core/application.(*Service).CaptureLoadedAccountWitness",
	}
	matched := 0
	for _, want := range required {
		for _, name := range names {
			if name == want {
				matched++
				break
			}
		}
	}
	if matched == len(required) {
		c.once.Do(func() {
			select {
			case c.reached <- loadedWitnessGateObservation{Functions: names}:
			default:
			}
		})
	}
	return channel
}

func waitLoadedNativeGate(t *testing.T, observed <-chan loadedWitnessGateObservation, done <-chan error) loadedWitnessGateObservation {
	t.Helper()
	timer := time.NewTimer(5 * time.Second)
	defer timer.Stop()
	select {
	case value := <-observed:
		return value
	case err := <-done:
		t.Fatal("capture ended before the real native gate callsite:", err)
	case <-timer.C:
		t.Fatal("actual capture did not reach the owned native gate callsite")
	}
	return loadedWitnessGateObservation{}
}

func loadedScopeName(scope model.AccountAuthLocalApiScope) string {
	switch scope {
	case model.AccountAuth_Limited:
		return "limited"
	case model.AccountAuth_JsonAPI:
		return "json-api"
	default:
		return fmt.Sprintf("scope-%d", scope)
	}
}
