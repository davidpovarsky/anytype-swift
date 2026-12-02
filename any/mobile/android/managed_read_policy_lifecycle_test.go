//go:build gomobile

package mobile

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"sync"
	"testing"
	"time"

	sdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/auth"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/embedded"
)

// TestBoundManagedReadPolicyLifecycle enters through the actual original
// gomobile functions, authorizes the running HTTP owner, and observes the
// resulting policy on a genuine second SDK's authenticated peer connection.
// Successful unauthorized health alone would not prove OpenSDK forwarding.
// Only local discovery is substituted, using the original Driver interface.
func TestBoundManagedReadPolicyLifecycle(t *testing.T) {
	reset(t)
	t.Cleanup(func() { reset(t) })
	if p2p.DriverFactory() != nil {
		t.Fatal("the isolated fixture requires the original default discovery factory")
	}
	discovery := new(boundPolicyDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return discovery })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })

	root, err := os.MkdirTemp("", "pro02-bound-managed-policy-")
	if err != nil {
		t.Fatal("create synthetic fixture directory")
	}
	t.Cleanup(func() {
		if t.Failed() {
			t.Logf("retained synthetic native databases after failure: %s", root)
			return
		}
		if err := os.RemoveAll(root); err != nil {
			t.Error("remove successful synthetic fixture directory")
		}
	})
	dataDir := filepath.Join(root, "native") // Must not exist before preflight.
	nodeconf, err := os.ReadFile(filepath.Join("..", "..", ".runtime-artifacts", "sdk-source", "e2e", "local.yml"))
	if err != nil {
		t.Fatal("read the original SDK local-network fixture")
	}
	nodeconf = regexp.MustCompile(`127\.0\.0\.1:[0-9]+`).ReplaceAll(nodeconf, []byte("127.0.0.1:1"))
	networkID, err := config.NodeconfNetworkId(nodeconf)
	if err != nil || networkID == "" {
		t.Fatal("the original localhost node configuration must have a valid network identity")
	}

	listener, err := net.Listen("tcp", loopbackEphemeral)
	if err != nil {
		t.Fatal("reserve the synthetic HTTP loopback address")
	}
	listenAddr := listener.Addr().String()
	if err := listener.Close(); err != nil {
		t.Fatal("release the synthetic HTTP address before the original bound start")
	}
	var tokenBytes [32]byte
	if _, err := rand.Read(tokenBytes[:]); err != nil {
		t.Fatal("create synthetic control token")
	}
	controlToken := hex.EncodeToString(tokenBytes[:])

	for _, invalid := range []string{"pinkha-managed-read-acl-v2", string(sdkconfig.ManagedReadPolicyV1) + " "} {
		result := StartBoundWithManagedReadPolicy(dataDir, listenAddr, string(nodeconf), "", "", "managed", controlToken, invalid)
		if result == nil || result.Code != embedded.CodeBadOptions || result.Message == "" || result.Address != "" || result.NetworkID != "" {
			t.Fatal("unknown or non-exact policy must return the original empty bad-options result")
		}
		if Address() != "" {
			t.Fatal("rejected policy left a published native listener")
		}
		if _, err := os.Stat(dataDir); !os.IsNotExist(err) {
			t.Fatal("rejected policy touched the native data directory")
		}
		boundPolicyRequireRebind(t, listenAddr)
	}
	// Do not call Stop between the rejected starts and the first valid start:
	// otherwise the fixture could conceal a leaked embedded owner reservation.

	mnemonic, err := auth.GenerateMnemonic()
	if err != nil {
		t.Fatal("generate synthetic account in memory")
	}
	accountID, accountSeed, err := auth.DeriveAccount(mnemonic, auth.DefaultAccountIndex)
	if err != nil {
		t.Fatal("derive the synthetic account in memory")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()

	for _, phase := range []struct {
		name   string
		policy bool
	}{
		{name: "legacy-seven-argument-default-off"},
		{name: "explicit-eight-argument-v1-restart", policy: true},
	} {
		if !t.Run(phase.name, func(t *testing.T) {
			var companion *sdk.SDK
			started := false
			t.Cleanup(func() {
				if started {
					if err := Stop(); err != nil {
						t.Error("drain the original embedded owner during fixture cleanup")
					}
				}
				if companion != nil {
					if err := companion.Close(); err != nil {
						t.Error("close the genuine companion SDK during fixture cleanup")
					}
				}
			})
			var result *BoundStartResult
			if phase.policy {
				result = StartBoundWithManagedReadPolicy(dataDir, listenAddr, string(nodeconf), "", "", "managed", controlToken, string(sdkconfig.ManagedReadPolicyV1))
			} else {
				result = StartBoundWithResult(dataDir, listenAddr, string(nodeconf), "", "", "managed", controlToken)
			}
			if result == nil || result.Code != embedded.CodeOK || result.Message != "" || result.Address != listenAddr || result.NetworkID != networkID {
				t.Fatal("the original bound start must return this actual listener and network identity")
			}
			started = true
			if Address() != result.Address {
				t.Fatal("the original singleton and bound result disagree")
			}
			transport := &http.Transport{Proxy: nil, DisableKeepAlives: true}
			client := &http.Client{Transport: transport, Timeout: 30 * time.Second}
			t.Cleanup(transport.CloseIdleConnections)
			baseURL := "http://" + result.Address
			var health api.HealthResponse
			boundPolicyHTTP(t, ctx, client, baseURL, controlToken, http.MethodGet, "/v1/health", nil, &health)
			if health.Account != "" || health.StartedAt.IsZero() || health.NetworkId != networkID {
				t.Fatal("managed restart must begin unauthorized on the pinned network")
			}
			// Use the original per-owner switch before authentication, including
			// on hosts whose managed local-discovery default is off. This only
			// enables our existing discovery Driver; it grants no policy or ACL.
			enabled := true
			var discoveryStatus api.LocalDiscoveryResponse
			boundPolicyHTTP(t, ctx, client, baseURL, controlToken, http.MethodPut, "/v1/local-discovery", api.LocalDiscoveryRequest{Enabled: &enabled}, &discoveryStatus)
			if !discoveryStatus.Enabled {
				t.Fatal("the original managed discovery switch did not admit the synthetic local fixture")
			}
			var authorized api.AuthResponse
			boundPolicyHTTP(t, ctx, client, baseURL, controlToken, http.MethodPost, "/v1/auth", api.AuthRequest{Mnemonic: mnemonic}, &authorized)
			if authorized.AccountId != accountID || authorized.AlreadyAuthorized || authorized.Mnemonic != "" {
				t.Fatal("actual managed authentication must boot the supplied in-memory account without exporting recovery material")
			}
			boundPolicyHTTP(t, ctx, client, baseURL, controlToken, http.MethodGet, "/v1/health", nil, &health)
			if health.Account != accountID || health.NetworkId != networkID {
				t.Fatal("the authenticated native owner must retain its account and network binding")
			}
			var status api.P2PStatusResponse
			boundPolicyHTTP(t, ctx, client, baseURL, controlToken, http.MethodGet, "/v1/debug/p2p", nil, &status)
			if status.PeerId == "" || !status.Enabled || !status.ListenerStarted || status.Port <= 0 || !status.LocalDiscovery || status.Global.Enabled {
				t.Fatal("the original SDK local peer listener must be active without a global relay")
			}

			_, private, err := ed25519.GenerateKey(rand.Reader)
			if err != nil {
				t.Fatal("create the distinct synthetic companion device key in memory")
			}
			companion, err = sdk.Open(ctx, sdkconfig.Config{
				Storage: sdkconfig.Storage{DataDir: filepath.Join(root, phase.name), Topology: sdkconfig.StorageShared},
				Network: sdkconfig.Network{NodeConfYAML: nodeconf, ManagedReadPolicy: sdkconfig.ManagedReadPolicyV1},
			}, boundPolicyIdentity{account: accountSeed, device: private.Seed()})
			if err != nil {
				t.Fatal("open the genuine companion SDK through its original public constructor")
			}
			if companion.Account().Id() != accountID || companion.PeerId() == status.PeerId {
				t.Fatal("the two original owners must share the account and have distinct native device identities")
			}
			remote := boundPolicyConnectedPeer(t, ctx, companion, status.PeerId)
			policy, present := secureservice.CtxManagedReadPolicy(remote.Context())
			if phase.policy {
				if !present || policy != secureservice.ManagedReadPolicyV1 {
					t.Fatal("explicit native V1 did not reach the actual authenticated secured-peer connection")
				}
				key, err := peer.CtxPubKey(remote.Context())
				if err != nil || key == nil || key.Account() != accountID {
					t.Fatal("the managed policy claim must be joined to this connection's verified original account")
				}
			} else if present || policy != "" {
				t.Fatal("the unchanged seven-argument API unexpectedly advertised a managed policy")
			}
			if err := Stop(); err != nil {
				t.Fatal("await original embedded owner shutdown")
			}
			started = false
			select {
			case <-remote.CloseChan():
			case <-time.After(10 * time.Second):
				t.Fatal("original native shutdown did not retire its actual secured-peer connection")
			case <-ctx.Done():
				t.Fatal("fixture deadline while awaiting actual peer retirement")
			}
			if _, present := secureservice.CtxManagedReadPolicy(remote.Context()); present {
				t.Fatal("a retired native connection retained a usable managed policy claim")
			}
			if err := companion.Close(); err != nil {
				t.Fatal("await original companion SDK shutdown")
			}
			companion = nil
			if Address() != "" {
				t.Fatal("original owner shutdown left a published listener")
			}
			boundPolicyRequireRebind(t, listenAddr)
		}) {
			return
		}
	}
}

func boundPolicyRequireRebind(t *testing.T, address string) {
	t.Helper()
	listener, err := net.Listen("tcp", address)
	if err != nil {
		t.Fatal("the exact prior HTTP address is still owned after rejection or drain")
	}
	if err := listener.Close(); err != nil {
		t.Fatal("close the HTTP-address rebind witness")
	}
}

func boundPolicyHTTP(t *testing.T, ctx context.Context, client *http.Client, baseURL, token, method, path string, input, output any) {
	t.Helper()
	var body []byte
	var err error
	if input != nil {
		body, err = json.Marshal(input)
		if err != nil {
			t.Fatalf("encode synthetic %s request", path)
		}
	}
	request, err := http.NewRequestWithContext(ctx, method, baseURL+path, bytes.NewReader(body))
	if err != nil {
		t.Fatalf("construct synthetic %s request", path)
	}
	request.Header.Set(api.ControlTokenHeader, token)
	if input != nil {
		request.Header.Set("Content-Type", "application/json")
	}
	response, err := client.Do(request)
	if err != nil {
		t.Fatalf("actual loopback %s %s failed", method, path)
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		t.Fatalf("actual loopback %s %s returned status %d", method, path, response.StatusCode)
	}
	// Neither request/reply bodies nor decoder errors enter diagnostics: auth
	// contains synthetic recovery material that must remain only in memory.
	raw, err := io.ReadAll(io.LimitReader(response.Body, (1<<20)+1))
	if err != nil || len(raw) > 1<<20 {
		t.Fatalf("read bounded original %s reply", path)
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	if err := decoder.Decode(output); err != nil {
		t.Fatalf("decode bounded original %s reply", path)
	}
	var trailing any
	if err := decoder.Decode(&trailing); err != io.EOF {
		t.Fatalf("original %s reply has trailing or invalid JSON", path)
	}
}

func boundPolicyConnectedPeer(t *testing.T, ctx context.Context, owner *sdk.SDK, remoteID string) peer.Peer {
	t.Helper()
	ticker := time.NewTicker(100 * time.Millisecond)
	defer ticker.Stop()
	deadline := time.NewTimer(45 * time.Second)
	defer deadline.Stop()
	for {
		remote, err := owner.PoolInternal().Pick(ctx, remoteID)
		if err == nil && remote != nil && !remote.IsClosed() && remote.Context().Err() == nil {
			if remote.Id() != remoteID {
				t.Fatal("original pool returned a different peer")
			}
			return remote
		}
		select {
		case <-ticker.C:
		case <-deadline.C:
			t.Fatal("original discovery did not establish the actual same-account SDK connection")
		case <-ctx.Done():
			t.Fatal("fixture deadline before the original SDK peer connection")
		}
	}
}

type boundPolicyIdentity struct{ account, device []byte }

func (i boundPolicyIdentity) AccountKey(context.Context) ([]byte, error) { return i.account, nil }
func (i boundPolicyIdentity) DeviceKey(context.Context) ([]byte, error)  { return i.device, nil }

// This is the original loopback discovery fixture's announcement/browse
// behavior. Native identity, signed credentials, connection and policy are
// produced solely by the two real SDK owners and their original transports.
type boundPolicyDiscovery struct{ peers sync.Map }

func (d *boundPolicyDiscovery) Announce(ctx context.Context, a p2p.Announcement) error {
	d.peers.Store(a.PeerId, a.Port)
	<-ctx.Done()
	d.peers.CompareAndDelete(a.PeerId, a.Port)
	return nil
}

func (d *boundPolicyDiscovery) Browse(ctx context.Context, _ string, found func(p2p.DiscoveredPeer), lost func(string)) error {
	ticker := time.NewTicker(100 * time.Millisecond)
	defer ticker.Stop()
	seen := map[string]int{}
	for {
		select {
		case <-ctx.Done():
			return nil
		case <-ticker.C:
			current := map[string]int{}
			d.peers.Range(func(key, value any) bool {
				id, port := key.(string), value.(int)
				current[id] = port
				if seen[id] != port {
					found(p2p.DiscoveredPeer{PeerId: id, Addrs: []string{net.JoinHostPort("127.0.0.1", strconv.Itoa(port))}})
				}
				return true
			})
			for id := range seen {
				if _, ok := current[id]; !ok {
					lost(id)
				}
			}
			seen = current
		}
	}
}
