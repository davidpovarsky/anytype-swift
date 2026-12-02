package secureservice

import (
	"bytes"
	"context"
	"io"
	"net"
	"strconv"
	"sync"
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
		{"only_client_opt_in", false, true},
		{"default_off", false, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			nc := testnodeconf.GenNodeConfig(2)
			server := newManagedLANFixture(t, nc, nc.GetAccountService(0), Config{AdvertiseManagedReadPolicy: tc.serverPolicy})
			client := newManagedLANFixture(t, nc, nc.GetAccountService(1), Config{AdvertiseManagedReadPolicy: tc.clientPolicy})
			inCtx, cancelIn := context.WithCancel(context.Background())
			outCtx, cancelOut := context.WithCancel(context.Background())
			t.Cleanup(cancelIn)
			t.Cleanup(cancelOut)
			in, out := exchangeManagedTLS(t, server, client, inCtx, outCtx)
			require.NoError(t, in.err)
			require.NoError(t, out.err)
			wantPolicy := tc.clientPolicy && tc.serverPolicy
			// The account-handshake deadline is not the payload lifetime.
			cancelIn()
			cancelOut()
			assertManagedPeer(t, in.ctx, client.acc, wantPolicy)
			assertManagedPeer(t, out.ctx, server.acc, wantPolicy)
			in.raw.reset()
			out.raw.reset()
			payload := []byte("synthetic-managed-payload-after-original-TLS-handshake")
			assertManagedPayload(t, in.conn, out.conn, payload)
			assertManagedPayload(t, out.conn, in.conn, payload)
			if wantPolicy {
				require.IsType(t, &managedTLSConn{}, in.conn)
				require.IsType(t, &managedTLSConn{}, out.conn)
				assert.NotEmpty(t, out.raw.written())
				assert.False(t, bytes.Contains(out.raw.written(), payload), "payload must stay inside the original TLS records")
				assert.False(t, bytes.Contains(in.raw.written(), payload), "both payload directions must retain TLS")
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
			} else {
				assert.Same(t, in.raw, in.conn)
				assert.Same(t, out.raw, out.conn)
				assert.Equal(t, payload, out.raw.written(), "legacy payload framing is unchanged")
				assert.Equal(t, payload, in.raw.written(), "legacy payload framing is unchanged")
			}
			// Closing the retained connection invalidates its own proof. Closing
			// raw endpoints first prevents close_notify from waiting on net.Pipe.
			_ = in.raw.Close()
			_ = out.raw.Close()
			_ = in.conn.Close()
			_ = out.conn.Close()
			for _, cctx := range []context.Context{in.ctx, out.ctx} {
				policy, ok := CtxManagedReadPolicy(cctx)
				assert.False(t, ok)
				assert.Empty(t, policy)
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
			in, out := exchangeManagedTLS(t, server, client, context.Background(), context.Background(), legacy)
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
			assert.Same(t, in.raw, in.conn)
			assert.Same(t, out.raw, out.conn)
			assertManagedPayload(t, in.conn, out.conn, []byte("original-legacy-payload"))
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
			in, out := exchangeManagedTLS(t, server, client, inCtx, outCtx, legacy)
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
		policy, ok := CtxManagedReadPolicy(candidate)
		assert.False(t, ok)
		assert.Empty(t, policy)
	}
}

// This reproduces the unsafe generic-call premise without TLS: the supplied
// peer ID and a previously captured, genuinely signed credential are mutually
// consistent. Verification of that static account signature alone must never
// create a transport-bound managed claim or advertise one to the other side.
func TestManagedReadPolicyGenericClaimedPeerReplayHasNoPolicy(t *testing.T) {
	nc := testnodeconf.GenNodeConfig(2)
	server := newManagedLANFixture(t, nc, nc.GetAccountService(0), Config{AdvertiseManagedReadPolicy: true})
	remote := nc.GetAccountService(1)
	verifier := newPeerSignVerifier(ProtoVersion, defaultCompatibleVersions, "captured:test", remote.Account())
	verifier.managedReadPolicy = ManagedReadPolicyV1
	captured := verifier.MakeCredentials(server.acc.Account().PeerId)
	encoded, err := captured.MarshalVT()
	require.NoError(t, err)
	// The replay side below holds only serialized captured credentials; it
	// neither signs during either exchange nor owns an authenticated channel.
	for _, inbound := range []bool{true, false} {
		t.Run(strconv.FormatBool(inbound), func(t *testing.T) {
			left, right := net.Pipe()
			t.Cleanup(func() { _ = left.Close(); _ = right.Close() })
			require.NoError(t, left.SetDeadline(time.Now().Add(10*time.Second)))
			require.NoError(t, right.SetDeadline(time.Now().Add(10*time.Second)))
			replayed := &handshakeproto.Credentials{}
			require.NoError(t, replayed.UnmarshalVT(encoded))
			checker := &managedCapturedCredentialChecker{
				credential: replayed,
				checker:    newNoVerifyChecker(ProtoVersion, defaultCompatibleVersions, "replay:test"),
			}
			done := make(chan error, 1)
			go func() {
				var err error
				if inbound {
					_, err = handshake.OutgoingHandshake(context.Background(), right, server.acc.Account().PeerId, checker)
				} else {
					_, err = handshake.IncomingHandshake(context.Background(), right, server.acc.Account().PeerId, checker)
				}
				done <- err
			}()
			var observed context.Context
			if inbound {
				observed, err = server.HandshakeInbound(context.Background(), left, remote.Account().PeerId)
			} else {
				observed, err = server.HandshakeOutbound(context.Background(), left, remote.Account().PeerId)
			}
			require.NoError(t, err)
			select {
			case err = <-done:
				require.NoError(t, err)
			case <-time.After(12 * time.Second):
				t.Fatal("generic replay exchange exceeded its bounded connection deadline")
			}
			assertManagedPeer(t, observed, remote, false)
			require.NotNil(t, checker.observed)
			var local handshakeproto.PayloadSignedPeerIds
			require.NoError(t, local.UnmarshalVT(checker.observed.Payload))
			assert.Empty(t, local.ManagedReadPolicy, "generic calls cannot negotiate retained managed payloads")
		})
	}
}

type managedCapturedCredentialChecker struct {
	credential *handshakeproto.Credentials
	checker    handshake.CredentialChecker
	observed   *handshakeproto.Credentials
}

func (c *managedCapturedCredentialChecker) MakeCredentials(string) *handshakeproto.Credentials {
	return c.credential
}
func (c *managedCapturedCredentialChecker) CheckCredential(peerID string, cred *handshakeproto.Credentials) (handshake.Result, error) {
	c.observed = proto.Clone(cred).(*handshakeproto.Credentials)
	return c.checker.CheckCredential(peerID, cred)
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
	ctx  context.Context
	conn net.Conn
	raw  *managedWireRecordingConn
	err  error
}

func exchangeManagedTLS(t *testing.T, server, client *fixture, inCtx, outCtx context.Context, legacy ...*fixture) (managedTLSResult, managedTLSResult) {
	t.Helper()
	serverPipe, clientPipe := net.Pipe()
	serverConn := &managedWireRecordingConn{Conn: serverPipe}
	clientConn := &managedWireRecordingConn{Conn: clientPipe}
	t.Cleanup(func() { _ = serverConn.Close(); _ = clientConn.Close() })
	require.NoError(t, serverConn.SetDeadline(time.Now().Add(10*time.Second)))
	require.NoError(t, clientConn.SetDeadline(time.Now().Add(10*time.Second)))
	isLegacy := func(fx *fixture) bool {
		for _, old := range legacy {
			if old == fx {
				return true
			}
		}
		return false
	}
	inbound := make(chan managedTLSResult, 1)
	go func() {
		var result context.Context
		var payload net.Conn = serverConn
		var err error
		if isLegacy(server) {
			result, err = server.SecureInbound(inCtx, serverConn)
		} else {
			result, payload, err = server.SecureInboundTransport(inCtx, serverConn)
		}
		inbound <- managedTLSResult{result, payload, serverConn, err}
	}()
	var outContext context.Context
	var outPayload net.Conn = clientConn
	var outErr error
	if isLegacy(client) {
		outContext, outErr = client.SecureOutbound(outCtx, clientConn)
	} else {
		outContext, outPayload, outErr = client.SecureOutboundTransport(outCtx, clientConn)
	}
	select {
	case in := <-inbound:
		return in, managedTLSResult{outContext, outPayload, clientConn, outErr}
	case <-time.After(12 * time.Second):
		t.Fatal("original secure inbound did not finish after bounded connection deadline")
		return managedTLSResult{}, managedTLSResult{}
	}
}

type managedWireRecordingConn struct {
	net.Conn
	mu   sync.Mutex
	data bytes.Buffer
}

func (c *managedWireRecordingConn) Write(data []byte) (int, error) {
	n, err := c.Conn.Write(data)
	c.mu.Lock()
	_, _ = c.data.Write(data[:n])
	c.mu.Unlock()
	return n, err
}

func (c *managedWireRecordingConn) reset() { c.mu.Lock(); c.data.Reset(); c.mu.Unlock() }
func (c *managedWireRecordingConn) written() []byte {
	c.mu.Lock()
	defer c.mu.Unlock()
	return bytes.Clone(c.data.Bytes())
}

func assertManagedPayload(t *testing.T, reader, writer net.Conn, payload []byte) {
	t.Helper()
	type received struct {
		data []byte
		err  error
	}
	result := make(chan received, 1)
	go func() {
		data := make([]byte, len(payload))
		_, err := io.ReadFull(reader, data)
		result <- received{data, err}
	}()
	n, err := writer.Write(payload)
	require.NoError(t, err)
	require.Equal(t, len(payload), n)
	select {
	case r := <-result:
		require.NoError(t, r.err)
		require.Equal(t, payload, r.data)
	case <-time.After(12 * time.Second):
		t.Fatal("payload did not finish within the original bounded connection deadline")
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
