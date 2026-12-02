package quic

import (
	"context"
	"io"
	"testing"
	"time"

	"github.com/stretchr/testify/require"
	"go.uber.org/mock/gomock"

	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/net/transport"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/nodeconf/mock_nodeconf"
	"github.com/anyproto/any-sync/testutil/accounttest"
)

// Actual original QUIC transport/account handshake, with ordinary client node
// types. This qualifies the connection proof, not a Space ACL or server policy.
func TestManagedReadPolicyOriginalQUICConnection(t *testing.T) {
	server := newManagedQuicFixture(t)
	client := newManagedQuicFixture(t)
	dial, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	t.Cleanup(cancel)
	out, err := client.Dial(dial, server.addr)
	require.NoError(t, err)
	t.Cleanup(func() { _ = out.Close() })
	var in transport.MultiConn
	select {
	case in = <-server.accepter.mcs:
	case <-dial.Done():
		t.Fatal("original QUIC inbound did not finish")
	}
	t.Cleanup(func() { _ = in.Close() })
	cancel()
	for _, pair := range []struct {
		connection transport.MultiConn
		remote     *fixture
	}{{in, client}, {out, server}} {
		peerID, err := peer.CtxPeerId(pair.connection.Context())
		require.NoError(t, err)
		require.Equal(t, pair.remote.acc.Account().PeerId, peerID)
		identity, err := peer.CtxIdentity(pair.connection.Context())
		require.NoError(t, err)
		wantIdentity, err := pair.remote.acc.Account().SignKey.GetPublic().Marshall()
		require.NoError(t, err)
		require.Equal(t, wantIdentity, identity)
		policy, ok := secureservice.CtxManagedReadPolicy(pair.connection.Context())
		require.True(t, ok, "closing the handshake stream and its timeout must not close the actual connection proof")
		require.Equal(t, secureservice.ManagedReadPolicyV1, policy)
	}
	payload := []byte("original-quic-managed-synthetic-payload")
	type received struct {
		data []byte
		err  error
	}
	done := make(chan received, 1)
	go func() {
		stream, err := in.Accept()
		if err != nil {
			done <- received{err: err}
			return
		}
		defer stream.Close()
		data := make([]byte, len(payload))
		_, err = io.ReadFull(stream, data)
		done <- received{data, err}
	}()
	stream, err := out.Open(context.Background())
	require.NoError(t, err)
	_, err = stream.Write(payload)
	require.NoError(t, err)
	require.NoError(t, stream.Close())
	select {
	case result := <-done:
		require.NoError(t, result.err)
		require.Equal(t, payload, result.data)
	case <-time.After(10 * time.Second):
		t.Fatal("original QUIC payload exceeded its bounded deadline")
	}
	require.NoError(t, out.Close())
	require.Eventually(t, func() bool {
		_, clientLive := secureservice.CtxManagedReadPolicy(out.Context())
		_, serverLive := secureservice.CtxManagedReadPolicy(in.Context())
		return !clientLive && !serverLive
	}, 3*time.Second, 10*time.Millisecond, "connection close must retire both proofs")
}

type managedQuicTestConf struct{ *testConf }

func (*managedQuicTestConf) GetSecureService() secureservice.Config {
	return secureservice.Config{AdvertiseManagedReadPolicy: true}
}

func newManagedQuicFixture(t *testing.T) *fixture {
	t.Helper()
	fx := &fixture{quicTransport: New().(*quicTransport), ctrl: gomock.NewController(t), acc: &accounttest.AccountTestService{}, accepter: &testAccepter{mcs: make(chan transport.MultiConn, 4)}, a: new(app.App)}
	fx.mockNodeConf = mock_nodeconf.NewMockService(fx.ctrl)
	fx.mockNodeConf.EXPECT().Init(gomock.Any())
	fx.mockNodeConf.EXPECT().Name().Return(nodeconf.CName).AnyTimes()
	fx.mockNodeConf.EXPECT().Run(ctx)
	fx.mockNodeConf.EXPECT().Close(ctx)
	fx.mockNodeConf.EXPECT().NodeTypes(gomock.Any()).Return([]nodeconf.NodeType(nil)).AnyTimes()
	fx.a.Register(fx.acc).Register(&managedQuicTestConf{newTestConf()}).Register(fx.mockNodeConf).Register(secureservice.New()).Register(fx.quicTransport).Register(fx.accepter)
	require.NoError(t, fx.a.Start(ctx))
	fx.addr = fx.listeners[0].Addr().String()
	t.Cleanup(func() { fx.finish(t) })
	return fx
}
