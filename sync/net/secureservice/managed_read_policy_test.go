package secureservice

import (
	"context"
	"net"
	"strconv"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"go.uber.org/mock/gomock"
	"google.golang.org/protobuf/proto"

	"github.com/anyproto/any-sync/accountservice"
	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/secureservice/handshake"
	"github.com/anyproto/any-sync/net/secureservice/handshake/handshakeproto"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/nodeconf/mock_nodeconf"
	"github.com/anyproto/any-sync/testutil/testnodeconf"
)

// These peers use the original libp2p TLS transport, account keys, credential
// framing and secure service. NodeTypes is empty in both directions, so this
// exercises ordinary client/LAN admission rather than the existing Tree fixture.
func TestManagedReadPolicyOriginalTLSLAN(t *testing.T) {
	for _, tc := range []struct {
		name         string
		serverPolicy bool
		clientPolicy bool
	}{
		{"both_opt_in", true, true},
		{"only_server_opt_in", true, false},
		{"default_off", false, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			nc := testnodeconf.GenNodeConfig(2)
			server := newManagedLANFixture(t, nc, nc.GetAccountService(0), Config{AdvertiseManagedReadPolicy: tc.serverPolicy})
			client := newManagedLANFixture(t, nc, nc.GetAccountService(1), Config{AdvertiseManagedReadPolicy: tc.clientPolicy})
			in, out := exchangeManagedTLS(t, server, client, context.Background(), context.Background())
			require.NoError(t, in.err)
			require.NoError(t, out.err)
			assertManagedPeer(t, in.ctx, client.acc, tc.clientPolicy)
			assertManagedPeer(t, out.ctx, server.acc, tc.serverPolicy)
			if tc.clientPolicy {
				// A caller's identity/peer override must not retain a policy
				// authenticated for the original TLS/account principal.
				for name, changed := range map[string]context.Context{
					"nil_identity":   peer.CtxWithIdentity(in.ctx, nil),
					"other_identity": peer.CtxWithIdentity(in.ctx, []byte("different-account")),
					"other_peer":     peer.CtxWithPeerId(in.ctx, "different-tls-peer"),
				} {
					policy, ok := CtxManagedReadPolicy(changed)
					assert.False(t, ok, name)
					assert.Empty(t, policy, name)
				}
			}
		})
	}
}

func TestManagedReadPolicyLegacyTLSLANHasNoPrincipal(t *testing.T) {
	for _, legacyIsServer := range []bool{false, true} {
		t.Run(strconv.FormatBool(legacyIsServer), func(t *testing.T) {
			nc := testnodeconf.GenNodeConfig(2)
			server := newManagedLANFixture(t, nc, nc.GetAccountService(0), Config{AdvertiseManagedReadPolicy: true})
			client := newManagedLANFixture(t, nc, nc.GetAccountService(1), Config{AdvertiseManagedReadPolicy: true})
			legacy, modern := client, server
			if legacyIsServer {
				legacy, modern = server, client
			}
			// The unchanged original checker is the exact old LAN behavior.
			old := newNoVerifyChecker(ProtoVersion, defaultCompatibleVersions, "legacy:test")
			legacy.inboundChecker = old
			legacy.opportunisticChecker = old
			in, out := exchangeManagedTLS(t, server, client, context.Background(), context.Background())
			require.NoError(t, in.err)
			require.NoError(t, out.err)
			modernContext := in.ctx
			if modern == client {
				modernContext = out.ctx
			}
			peerID, err := peer.CtxPeerId(modernContext)
			require.NoError(t, err)
			assert.Equal(t, legacy.acc.Account().PeerId, peerID)
			identity, _ := peer.CtxIdentity(modernContext)
			assert.Empty(t, identity)
			policy, ok := CtxManagedReadPolicy(modernContext)
			assert.False(t, ok)
			assert.Empty(t, policy)
		})
	}
}

func TestManagedReadPolicyStrictTLSStillRejectsLegacy(t *testing.T) {
	for _, mode := range []string{"configured_inbound", "context_inbound", "context_outbound"} {
		t.Run(mode, func(t *testing.T) {
			nc := testnodeconf.GenNodeConfig(2)
			serverConf := Config{}
			if mode == "configured_inbound" {
				serverConf.RequireClientAuth = true
			}
			server := newManagedLANFixture(t, nc, nc.GetAccountService(0), serverConf)
			client := newManagedLANFixture(t, nc, nc.GetAccountService(1), Config{})
			inCtx, outCtx := context.Background(), context.Background()
			legacy := client
			if mode == "context_outbound" {
				legacy = server
				outCtx = CtxAllowAccountCheck(outCtx)
			} else if mode == "context_inbound" {
				inCtx = CtxAllowAccountCheck(inCtx)
			}
			old := newNoVerifyChecker(ProtoVersion, defaultCompatibleVersions, "legacy:test")
			legacy.inboundChecker = old
			legacy.opportunisticChecker = old
			in, out := exchangeManagedTLS(t, server, client, inCtx, outCtx)
			assert.Error(t, in.err)
			assert.Error(t, out.err)
			assert.Nil(t, in.ctx)
			assert.Nil(t, out.ctx)
		})
	}
}

func TestManagedReadPolicyInvalidSignedNeverDowngrades(t *testing.T) {
	local, remote := newTestAccData(t), newTestAccData(t)
	localSigned := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "local:test", local)
	remoteSigned := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "remote:test", remote)
	remoteSigned.managedReadPolicy = ManagedReadPolicyV1
	checker := newOpportunisticChecker(localSigned, newNoVerifyChecker(ProtoVersion, defaultCompatibleVersions, "local:test"))
	for _, tc := range []struct {
		name   string
		mutate func(*handshakeproto.Credentials)
	}{
		{"malformed_payload", func(c *handshakeproto.Credentials) { c.Payload = []byte{0xff} }},
		{"unknown_type", func(c *handshakeproto.Credentials) { c.Type = handshakeproto.CredentialsType(99) }},
		{"wrong_protocol", func(c *handshakeproto.Credentials) { c.Version = ProtoVersion + 100 }},
		{"excluded_client", func(c *handshakeproto.Credentials) { c.ClientVersion = "middle:v0.36.6" }},
		{"wrong_signature", func(c *handshakeproto.Credentials) {
			var p handshakeproto.PayloadSignedPeerIds
			require.NoError(t, p.UnmarshalVT(c.Payload))
			p.Sign[0] ^= 0xff
			c.Payload, _ = p.MarshalVT()
		}},
		{"missing_account", func(c *handshakeproto.Credentials) {
			var p handshakeproto.PayloadSignedPeerIds
			require.NoError(t, p.UnmarshalVT(c.Payload))
			p.Identity = nil
			c.Payload, _ = p.MarshalVT()
		}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			cred := remoteSigned.MakeCredentials(local.PeerId)
			tc.mutate(cred)
			result, err := checker.CheckCredential(remote.PeerId, cred)
			require.Error(t, err)
			assert.Empty(t, result.Identity)
			assert.Empty(t, result.ManagedReadPolicy)
		})
	}
	for name, call := range map[string]func() (handshake.Result, error){
		"nil_credential": func() (handshake.Result, error) { return checker.CheckCredential(remote.PeerId, nil) },
		"wrong_tls_peer": func() (handshake.Result, error) {
			return checker.CheckCredential("another-tls-peer", remoteSigned.MakeCredentials(local.PeerId))
		},
	} {
		t.Run(name, func(t *testing.T) {
			result, err := call()
			require.Error(t, err)
			assert.Empty(t, result.Identity)
			assert.Empty(t, result.ManagedReadPolicy)
		})
	}
	// Relabeling a signed payload as old SkipVerify does not confer either
	// authority. A managed sender will therefore refuse plaintext delivery.
	legacy := remoteSigned.MakeCredentials(local.PeerId)
	legacy.Type = handshakeproto.CredentialsType_SkipVerify
	result, err := checker.CheckCredential(remote.PeerId, legacy)
	require.NoError(t, err)
	assert.Empty(t, result.Identity)
	assert.Empty(t, result.ManagedReadPolicy)
}

func TestManagedReadPolicyOriginalWireRoundTrips(t *testing.T) {
	local, remote := newTestAccData(t), newTestAccData(t)
	reader := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "local:test", local)
	writer := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "remote:test", remote)
	for _, policy := range []string{"", ManagedReadPolicyV1, "future-policy-unsupported"} {
		writer.managedReadPolicy = policy
		cred := writer.MakeCredentials(local.PeerId)
		var fromVT handshakeproto.PayloadSignedPeerIds
		require.NoError(t, fromVT.UnmarshalVT(cred.Payload))
		assert.Equal(t, policy, fromVT.ManagedReadPolicy)
		standard, err := proto.Marshal(&fromVT)
		require.NoError(t, err)
		var fromStandard handshakeproto.PayloadSignedPeerIds
		require.NoError(t, fromStandard.UnmarshalVT(standard))
		assert.True(t, proto.Equal(&fromVT, &fromStandard))
		vt, err := fromStandard.MarshalVT()
		require.NoError(t, err)
		var standardRead handshakeproto.PayloadSignedPeerIds
		require.NoError(t, proto.Unmarshal(vt, &standardRead))
		assert.True(t, proto.Equal(&fromVT, &standardRead))
		cred.Payload = standard
		result, err := reader.CheckCredential(remote.PeerId, cred)
		require.NoError(t, err)
		assert.Equal(t, policy, result.ManagedReadPolicy)
		// No field3 is required for an old signed peer. The original signature
		// remains valid on both old and extended payloads.
		fromVT.ManagedReadPolicy = ""
		cred.Payload, err = fromVT.MarshalVT()
		require.NoError(t, err)
		result, err = reader.CheckCredential(remote.PeerId, cred)
		require.NoError(t, err)
		assert.Empty(t, result.ManagedReadPolicy)
		assert.NotEmpty(t, result.Identity)
	}
}

func TestManagedReadPolicyConcurrentCredentialsAreIndependent(t *testing.T) {
	local, remote := newTestAccData(t), newTestAccData(t)
	reader := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "local:test", local)
	writer := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "remote:test", remote)
	writer.managedReadPolicy = ManagedReadPolicyV1
	checker := newOpportunisticChecker(writer, newNoVerifyChecker(ProtoVersion, defaultCompatibleVersions, "remote:test"))
	for i := 0; i < 16; i++ {
		t.Run(strconv.Itoa(i), func(t *testing.T) {
			t.Parallel()
			first := checker.MakeCredentials(local.PeerId)
			second := checker.MakeCredentials(local.PeerId)
			require.NotSame(t, first, second)
			first.Payload[0] ^= 0xff
			result, err := reader.CheckCredential(remote.PeerId, second)
			require.NoError(t, err)
			assert.Equal(t, ManagedReadPolicyV1, result.ManagedReadPolicy)
			assert.NotEmpty(t, result.Identity)
		})
	}
}

func TestManagedReadPolicyCannotExistWithoutPrincipal(t *testing.T) {
	for _, candidate := range []context.Context{
		context.Background(),
		peer.CtxWithPeerId(context.Background(), "tls-peer"),
		peer.CtxWithIdentity(peer.CtxWithPeerId(context.Background(), "tls-peer"), nil),
		peer.CtxWithIdentity(context.Background(), []byte("account-without-tls-peer")),
	} {
		policy, ok := CtxManagedReadPolicy(ctxWithManagedReadPolicy(candidate, ManagedReadPolicyV1))
		assert.False(t, ok)
		assert.Empty(t, policy)
	}
}

type managedHandshakeTestConfig struct {
	*testnodeconf.Config
	secure Config
}

func (c *managedHandshakeTestConfig) GetSecureService() Config { return c.secure }

func newManagedLANFixture(t *testing.T, nc *testnodeconf.Config, acc accountservice.Service, conf Config) *fixture {
	t.Helper()
	fx := &fixture{
		ctrl:          gomock.NewController(t),
		secureService: New().(*secureService),
		acc:           acc,
		a:             new(app.App),
	}
	fx.mockNodeConf = mock_nodeconf.NewMockService(fx.ctrl)
	fx.mockNodeConf.EXPECT().Init(gomock.Any())
	fx.mockNodeConf.EXPECT().Name().Return(nodeconf.CName).AnyTimes()
	fx.mockNodeConf.EXPECT().Run(ctx)
	fx.mockNodeConf.EXPECT().Close(ctx)
	fx.mockNodeConf.EXPECT().NodeTypes(gomock.Any()).Return([]nodeconf.NodeType(nil)).AnyTimes()
	fx.a.Register(acc).Register(&managedHandshakeTestConfig{Config: nc, secure: conf}).Register(fx.mockNodeConf).Register(fx.secureService)
	require.NoError(t, fx.a.Start(ctx))
	t.Cleanup(func() { fx.Finish(t) })
	return fx
}

type managedTLSResult struct {
	ctx context.Context
	err error
}

func exchangeManagedTLS(t *testing.T, server, client *fixture, inCtx, outCtx context.Context) (managedTLSResult, managedTLSResult) {
	t.Helper()
	serverConn, clientConn := net.Pipe()
	t.Cleanup(func() { _ = serverConn.Close(); _ = clientConn.Close() })
	require.NoError(t, serverConn.SetDeadline(time.Now().Add(10*time.Second)))
	require.NoError(t, clientConn.SetDeadline(time.Now().Add(10*time.Second)))
	inbound := make(chan managedTLSResult, 1)
	go func() {
		result, err := server.SecureInbound(inCtx, serverConn)
		inbound <- managedTLSResult{result, err}
	}()
	outContext, outErr := client.SecureOutbound(outCtx, clientConn)
	select {
	case in := <-inbound:
		return in, managedTLSResult{outContext, outErr}
	case <-time.After(12 * time.Second):
		t.Fatal("original secure inbound did not finish after bounded connection deadline")
		return managedTLSResult{}, managedTLSResult{}
	}
}

func assertManagedPeer(t *testing.T, ctx context.Context, remote accountservice.Service, wantPolicy bool) {
	t.Helper()
	peerID, err := peer.CtxPeerId(ctx)
	require.NoError(t, err)
	assert.Equal(t, remote.Account().PeerId, peerID)
	identity, err := peer.CtxIdentity(ctx)
	require.NoError(t, err)
	wantIdentity, err := remote.Account().SignKey.GetPublic().Marshall()
	require.NoError(t, err)
	assert.Equal(t, wantIdentity, identity)
	assert.NotEmpty(t, identity)
	policy, ok := CtxManagedReadPolicy(ctx)
	assert.Equal(t, wantPolicy, ok)
	if wantPolicy {
		assert.Equal(t, ManagedReadPolicyV1, policy)
	} else {
		assert.Empty(t, policy)
	}
}
