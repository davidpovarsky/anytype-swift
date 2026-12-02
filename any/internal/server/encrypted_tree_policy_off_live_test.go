//go:build linux && mobile && pinkha_managed_live_acl_acceptance && pinkha_encrypted_tree_acceptance

package server

// Source-only until the separate compile and live allocations in
// ENCRYPTED-TREE-POLICY-OFF.md have produced their own receipts. The old live ACL
// fixture supplies unchanged deployment/authenticated-pool helpers only; its
// test is never selected by this fixture.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"encoding/json"
	"errors"
	"io"
	"os"
	"path/filepath"
	"sort"
	"syscall"
	"testing"
	"time"

	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree"
	treeresponse "github.com/anyproto/any-sync/commonspace/object/tree/synctree/response"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/spacesyncproto"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/page"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
	"storj.io/drpc"
)

const encryptedTreeProductionSource = "2d52239d1e6fce1a76c3eaee5cfd4ec283f8bffb"

// headSync.DiffSync resets the original 30-second periodic timer after its
// awaited round. Keep the entire mutation/observation interval below it.
// Recovery-triggered rounds are still possible; an observed round or peer
// replacement invalidates the warm attribution, rather than becoming a pass.
const encryptedTreeWarmWindow = 25 * time.Second

type encryptedTreeCipherRecord struct {
	ChangeID                string `json:"changeID"`
	RawSHA256               string `json:"rawSHA256"`
	CipherSHA256            string `json:"cipherSHA256"`
	ReadKeyID               string `json:"readKeyID"`
	SignerAccount           string `json:"signerAccount"`
	CIDAndSignatureVerified bool   `json:"cidAndSignatureVerified"`
}

type encryptedTreeRawObservation struct {
	managedLiveACLRawWitness
	RootChangeType string                      `json:"rootChangeType"`
	Encrypted      []encryptedTreeCipherRecord `json:"encrypted"`
}

type encryptedTreeRound struct {
	PeerID        string `json:"peerID"`
	CompletedAtNS int64  `json:"completedAtUnixNano"`
	New           int    `json:"new"`
	Changed       int    `json:"changed"`
}

func TestOriginalEncryptedPolicyOffSDKTreeMaterialization(t *testing.T) {
	// Deliberately no Parallel, Skip, staging fallback, service starts, direct
	// peer injection or mutation of the old live ACL fixture.
	deployment, conf, nodeYAML, deploymentHash := managedLiveACLPreflight(t)
	require.Equal(t, encryptedTreeProductionSource, deployment.NativeSourceCommit)
	require.Equal(t, encryptedTreeProductionSource, deployment.SharedSyncSourceCommit)

	evidenceRoot := os.Getenv("PINKHA_ENCRYPTED_TREE_EVIDENCE_DIR")
	require.True(t, filepath.IsAbs(evidenceRoot))
	require.Equal(t, filepath.Clean(evidenceRoot), evidenceRoot)
	info, err := os.Lstat(evidenceRoot)
	managedLiveACLNoError(t, err, "encrypted-evidence-parent")
	require.True(t, info.IsDir() && info.Mode()&os.ModeSymlink == 0)
	require.Zero(t, info.Mode().Perm()&0077, "private evidence parent required")
	stat, ok := info.Sys().(*syscall.Stat_t)
	require.True(t, ok)
	require.Equal(t, uint32(os.Getuid()), stat.Uid)

	runDir, err := os.MkdirTemp(evidenceRoot, "native-encrypted-tree-")
	managedLiveACLNoError(t, err, "encrypted-private-run-directory")
	stateDir := filepath.Join(runDir, "native")
	managedLiveACLNoError(t, os.Mkdir(stateDir, 0700), "encrypted-private-native-directory")
	receipt := managedLiveACLReceipt{
		Contract: "pinkha-encrypted-tree-policy-off-result-v1", Selection: t.Name(),
		Topology: "configured-tree-only", StartedAt: time.Now().UTC(),
		Phase: "open-original-writer", DeploymentSHA256: deploymentHash,
		ClientSHA256: managedLiveACLHash(nodeYAML), Public: map[string]any{
			"configurationID": conf.Id, "networkID": conf.NetworkId, "epoch": conf.Epoch,
			"nativeSourceCommit":     deployment.NativeSourceCommit,
			"sharedSyncSourceCommit": deployment.SharedSyncSourceCommit,
			"nodeSourceCommit":       deployment.NodeSourceCommit,
			"managedReadPolicy":      "", "directPeerDiscovery": false,
			"periodicHeadSyncSeconds": 30, "warmWindowMilliseconds": encryptedTreeWarmWindow.Milliseconds(),
			"syntheticDirectoryBasename":  filepath.Base(runDir),
			"warmSubscriptionAttribution": "not_yet_observed",
		},
	}
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Minute)
	owners := make([]*sdk.SDK, 2)
	identities := make([]unifiedPeerIdentity, 2)
	var subscription space.QuerySubscription
	t.Cleanup(func() {
		if subscription != nil {
			if closeErr := subscription.Close(); closeErr != nil {
				receipt.Phase = "original-subscription-drain-failed"
				receipt.Public["drainErrorSHA256"] = managedLiveACLHash([]byte(closeErr.Error()))
				t.Errorf("subscription close failed: type=%T digest=%s", closeErr, managedLiveACLHash([]byte(closeErr.Error())))
			}
		}
		for i := range owners {
			if owners[i] != nil {
				if closeErr := owners[i].Close(); closeErr != nil {
					receipt.Phase = "original-owner-drain-failed"
					receipt.Public["drainOwnerIndex"] = i
					receipt.Public["drainErrorSHA256"] = managedLiveACLHash([]byte(closeErr.Error()))
					t.Errorf("original owner %d close failed: type=%T digest=%s", i, closeErr, managedLiveACLHash([]byte(closeErr.Error())))
				}
				owners[i] = nil
			}
		}
		cancel()
		for _, identity := range identities {
			clear(identity.account)
			clear(identity.device)
		}
		receipt.FinishedAt = time.Now().UTC()
		receipt.Status = "failed"
		receipt.SyntheticStateRetained = true
		if !t.Failed() {
			receipt.Status = "passed"
		}
		// No signing/decryption key, raw envelope, plaintext or daemon output is
		// exported. Retain the original private databases on either outcome.
		body, encodeErr := json.MarshalIndent(receipt, "", "  ")
		if encodeErr == nil {
			encodeErr = os.WriteFile(filepath.Join(runDir, "RESULT.json"), append(body, '\n'), 0600)
		}
		if encodeErr != nil {
			t.Errorf("public encrypted result receipt failed: %T; retained path=%s", encodeErr, runDir)
		}
		t.Logf("synthetic encrypted native evidence: %s (status=%s)", runDir, receipt.Status)
	})
	key := func() []byte {
		_, secret, keyErr := ed25519.GenerateKey(rand.Reader)
		managedLiveACLNoError(t, keyErr, "encrypted-synthetic-key-generation")
		require.Len(t, secret, ed25519.PrivateKeySize)
		return secret
	}
	identities[0] = unifiedPeerIdentity{account: key(), device: key()}
	identities[1] = unifiedPeerIdentity{account: identities[0].account, device: key()}
	treeIDs := managedLiveACLTreeIDs(conf)
	require.Len(t, treeIDs, 3)
	openOwner := func(index int) {
		t.Helper()
		require.Nil(t, owners[index], "drain original owner before reopening")
		off := false
		owner, openErr := sdk.Open(ctx, sdkconfig.Config{
			Storage: sdkconfig.Storage{DataDir: filepath.Join(stateDir, []string{"writer", "receiver"}[index]), Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeYAML, ManagedReadPolicy: ""},
			P2P:     sdkconfig.P2P{Enabled: &off, LocalDiscovery: &off, Global: sdkconfig.GlobalP2P{Enabled: &off}},
			Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
		}, identities[index])
		managedLiveACLNoError(t, openErr, "encrypted-sdk-open")
		owners[index] = owner
		encryptedTreeNoDirectPeers(t, owner)
		managedLiveACLCheckConfiguration(t, ctx, owner, conf)
		for _, id := range treeIDs {
			encryptedTreePolicyOffPeer(t, managedLiveACLPeer(t, ctx, owner, id, false), id)
		}
	}
	closeOwner := func(index int) {
		t.Helper()
		require.NotNil(t, owners[index])
		managedLiveACLNoError(t, owners[index].Close(), "encrypted-original-owner-drain")
		owners[index] = nil
	}

	openOwner(0)
	accountID, writerID := owners[0].Account().Id(), owners[0].PeerId()
	receipt.Public["accountID"] = accountID
	receipt.Public["writerPeerID"] = writerID

	receipt.Phase = "ordinary-encrypted-create"
	writerSpace, err := owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 synthetic encrypted Tree regression"})
	managedLiveACLNoError(t, err, "ordinary-encrypted-space-create")
	spaceID := writerSpace.Id()
	objectID, err := writerSpace.Objects().Create(ctx, space.CreateObjectOpts{Type: page.TypeId, ManagedPlaintext: false})
	managedLiveACLNoError(t, err, "ordinary-encrypted-object-create")
	managed, err := space.IsManagedPlaintextDocument(ctx, writerSpace, objectID)
	managedLiveACLNoError(t, err, "ordinary-encrypted-classification")
	require.False(t, managed)
	beforeText := "PRO02 encrypted initial / עברית / e\u0301 / " + uuid.NewString()
	afterText := "PRO02 encrypted updated / עברית / e\u0301 / " + uuid.NewString()
	created, err := editor.Create(ctx, writerSpace, objectID, editor.Dataset,
		editor.CreateInput{Type: editor.TypeParagraph, Text: beforeText})
	managedLiveACLNoError(t, err, "ordinary-encrypted-block-create")
	require.Empty(t, created.Rejections)
	require.Len(t, created.RecordIds, 1)
	require.NotEmpty(t, created.ChangeId)
	blockID := created.RecordIds[0]
	initial := encryptedTreeReadBlock(t, ctx, writerSpace, objectID, blockID, beforeText)
	receipt.Public["spaceID"], receipt.Public["objectID"], receipt.Public["blockID"] = spaceID, objectID, blockID
	receipt.Public["createChangeID"] = created.ChangeId
	receipt.Public["initialTextSHA256"], receipt.Public["updatedTextSHA256"] =
		managedLiveACLHash([]byte(beforeText)), managedLiveACLHash([]byte(afterText))

	receipt.Phase = "tree-ciphertext-before-fresh-receiver"
	managedLiveACLNoError(t, owners[0].Spaces().SyncSpaceList(ctx), "writer-original-space-index-push")
	createRaw := encryptedTreeAwaitRaw(t, ctx, owners[0], writerSpace, treeIDs, objectID,
		accountID, []string{created.ChangeId}, []string{beforeText})
	receipt.Public["createTreeObservations"] = createRaw
	encryptedTreePublishAccountIndex(t, ctx, owners[0], treeIDs, spaceID, accountID, &receipt)
	// The first receiver cannot read from an in-process writer or its database.
	closeOwner(0)
	_, err = os.Lstat(filepath.Join(stateDir, "receiver"))
	require.True(t, os.IsNotExist(err), "receiver native directory must be new")
	receipt.Public["receiverDirectoryInitiallyAbsent"] = true

	receipt.Phase = "fresh-authorized-receiver-materialization"
	openOwner(1)
	require.Equal(t, accountID, owners[1].Account().Id())
	receiverID := owners[1].PeerId()
	require.NotEqual(t, writerID, receiverID)
	receipt.Public["receiverPeerID"] = receiverID
	managedLiveACLNoError(t, owners[1].Spaces().WaitListSynced(ctx), "receiver-original-account-space-index")
	receiverSpace := encryptedTreeAwaitColdSpace(t, ctx, owners[1], spaceID, &receipt)
	managedLiveACLNoError(t, receiverSpace.WaitIndexSynced(ctx), "receiver-original-object-index")
	encryptedTreeAwaitBlock(t, ctx, receiverSpace, objectID, blockID, beforeText)
	fresh := encryptedTreeReadBlock(t, ctx, receiverSpace, objectID, blockID, beforeText)
	require.Equal(t, initial.Nav, fresh.Nav)
	managed, err = space.IsManagedPlaintextDocument(ctx, receiverSpace, objectID)
	managedLiveACLNoError(t, err, "receiver-encrypted-classification")
	require.False(t, managed)
	receipt.Public["freshReceiverMaterialized"] = true

	receipt.Phase = "warm-subscription-baseline"
	openOwner(0)
	require.Equal(t, accountID, owners[0].Account().Id())
	require.Equal(t, writerID, owners[0].PeerId())
	writerSpace, err = owners[0].Spaces().Get(ctx, spaceID)
	managedLiveACLNoError(t, err, "reopened-original-writer-space")
	encryptedTreeReadBlock(t, ctx, writerSpace, objectID, blockID, beforeText)
	query, err := receiverSpace.Query(objectID, editor.Dataset).
		Filter(map[string]any{"id": blockID}).Subscribe(ctx, space.QueryOpts{})
	managedLiveACLNoError(t, err, "original-receiver-query-subscribe")
	subscription = query.Sub
	require.NotNil(t, subscription)
	require.Len(t, query.Initial, 1)
	require.NotNil(t, query.Initial[0])
	require.Equal(t, blockID, query.Initial[0].GetString("id"))
	if query.Initial[0].GetString(editor.FieldText) != beforeText {
		t.Fatal("original subscription baseline text differs")
	}
	// Let the original initial stream-reopen debounce finish, then await one
	// real round and reset the original timer. This is setup, before mutation.
	settle := time.NewTimer(time.Second)
	select {
	case <-ctx.Done():
		settle.Stop()
		t.Fatal("context ended before original subscription baseline")
	case <-settle.C:
	}
	managedLiveACLNoError(t, receiverSpace.SyncHeads(ctx), "receiver-original-baseline-round")
	resetAt := time.Now() // carries the Go monotonic clock
	roundsBefore := encryptedTreeRounds(t, receiverSpace, treeIDs)
	require.NotEmpty(t, roundsBefore)
	peersBefore := encryptedTreePickPeers(t, ctx, owners[1], treeIDs)
	receipt.Public["receiverRoundsBefore"] = roundsBefore
	receipt.Public["warmSubscriptionAttribution"] = "observing"

	receipt.Phase = "ordinary-encrypted-update-and-original-subscription"
	textJSON, err := json.Marshal(afterText)
	managedLiveACLNoError(t, err, "ordinary-update-input-encoding")
	updated, err := editor.Patch(ctx, writerSpace, objectID, editor.Dataset, blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{editor.FieldText: textJSON}})
	managedLiveACLNoError(t, err, "ordinary-encrypted-block-update")
	require.Empty(t, updated.Rejections)
	require.NotEmpty(t, updated.ChangeId)
	require.NotEqual(t, created.ChangeId, updated.ChangeId)
	require.Equal(t, []string{blockID}, updated.RecordIds)
	receipt.Public["updateChangeID"] = updated.ChangeId

	// From resetAt to the end of this monotonic window: no receiver SyncHeads,
	// WaitIndexSynced, Get of a cold object, RPC, or redial. Pick is cache-only.
	// WaitOne consumes the existing original local apply subscription.
	warmEnd := resetAt.Add(encryptedTreeWarmWindow)
	warmCtx, warmCancel := context.WithDeadline(ctx, warmEnd)
	defer warmCancel()
	matchCount := 0
	var firstEventElapsed time.Duration
	for time.Now().Before(warmEnd) {
		encryptedTreeRequireStable(t, ctx, owners[1], receiverSpace, treeIDs, peersBefore, roundsBefore, &receipt)
		if err := subscription.Err(); err != nil {
			receipt.Public["warmSubscriptionAttribution"] = "unqualified_subscription_ended"
			managedLiveACLNoError(t, err, "original-subscription-ended")
		}
		waitCtx, waitCancel := context.WithTimeout(warmCtx, 100*time.Millisecond)
		event, eventErr := subscription.Events().WaitOne(waitCtx)
		waitCancel()
		if errors.Is(eventErr, context.DeadlineExceeded) {
			continue
		}
		if eventErr != nil {
			receipt.Public["warmSubscriptionAttribution"] = "unqualified_subscription_wait"
			managedLiveACLNoError(t, eventErr, "original-subscription-wait")
		}
		if len(event.Removed) != 0 {
			t.Fatal("native existing paragraph disappeared during ordinary update")
		}
		for _, record := range event.Updated {
			if record.Id != blockID || record.Doc == nil || record.Doc.GetString(editor.FieldText) != afterText {
				continue
			}
			require.NotEmpty(t, event.VersionId, "original apply event required, not a window reread")
			require.Equal(t, blockID, record.Doc.GetString("id"))
			if matchCount == 0 {
				firstEventElapsed = time.Since(resetAt)
			}
			matchCount++
		}
		for _, record := range event.Added {
			if record.Id == blockID {
				t.Fatal("already-materialized paragraph unexpectedly re-added")
			}
		}
	}
	// Check after the window too, using the still-live parent context. Any
	// observed completed round or replaced/closed peer makes attribution fail.
	encryptedTreeRequireStable(t, ctx, owners[1], receiverSpace, treeIDs, peersBefore, roundsBefore, &receipt)
	require.Equal(t, 1, matchCount, "exactly one native update event required inside the bounded window")
	require.Less(t, firstEventElapsed, encryptedTreeWarmWindow)
	require.Less(t, time.Since(resetAt), 30*time.Second, "host scheduling overrun cannot qualify the warm window")
	receipt.Public["warmSubscriptionAttribution"] = "observed_update_without_completed_round_or_peer_replacement"
	receipt.Public["warmElapsedMilliseconds"] = time.Since(resetAt).Milliseconds()
	receipt.Public["firstUpdateEventMilliseconds"] = firstEventElapsed.Milliseconds()
	receipt.Public["matchingUpdateEvents"] = matchCount
	receipt.Public["receiverRoundsAfter"] = encryptedTreeRounds(t, receiverSpace, treeIDs)
	current := encryptedTreeReadBlock(t, ctx, receiverSpace, objectID, blockID, afterText)
	require.Equal(t, initial.Nav, current.Nav)
	encryptedTreeNoDirectPeers(t, owners[0])
	encryptedTreeNoDirectPeers(t, owners[1])

	receipt.Phase = "updated-tree-ciphertext-and-native-frontier"
	updateRaw := encryptedTreeAwaitRaw(t, ctx, owners[0], writerSpace, treeIDs, objectID,
		accountID, []string{created.ChangeId, updated.ChangeId}, []string{beforeText, afterText})
	receipt.Public["updateTreeObservations"] = updateRaw
	writerHeads := encryptedTreeObjectHeads(t, ctx, writerSpace, objectID)
	receiverHeads := encryptedTreeObjectHeads(t, ctx, receiverSpace, objectID)
	require.Equal(t, writerHeads, receiverHeads)
	require.Contains(t, writerHeads, updated.ChangeId)
	for _, raw := range updateRaw {
		require.Equal(t, writerHeads, raw.Heads)
	}
	receipt.Public["currentNativeHeads"] = writerHeads
	managedLiveACLNoError(t, subscription.Close(), "original-subscription-close")
	subscription = nil
	closeOwner(0)
	closeOwner(1)

	receipt.Phase = "same-owner-database-cold-reopen"
	openOwner(1)
	require.Equal(t, accountID, owners[1].Account().Id())
	require.Equal(t, receiverID, owners[1].PeerId())
	receiverSpace, err = owners[1].Spaces().Get(ctx, spaceID)
	managedLiveACLNoError(t, err, "cold-reopened-original-receiver-space")
	reopened := encryptedTreeReadBlock(t, ctx, receiverSpace, objectID, blockID, afterText)
	require.Equal(t, initial.Nav, reopened.Nav)
	require.Equal(t, writerHeads, encryptedTreeObjectHeads(t, ctx, receiverSpace, objectID))
	receipt.Public["coldReceiverReopened"] = true
	receipt.Public["nativeIDsPreserved"] = true
	receipt.Public["sameProcessOwnerRestartOnly"] = true
	receipt.Phase = "complete"
}

func encryptedTreeNoDirectPeers(t *testing.T, owner *sdk.SDK) {
	t.Helper()
	status := owner.P2PStatus()
	require.False(t, status.Enabled)
	require.False(t, status.LocalDiscovery)
	require.False(t, status.ListenerStarted)
	require.Zero(t, status.Port)
	require.Empty(t, status.Peers)
	require.False(t, status.Global.Enabled)
	require.False(t, status.Global.RelayConnected)
	require.Empty(t, status.Global.Peers)
	require.False(t, status.Global.Account.Enabled)
}

func encryptedTreePolicyOffPeer(t *testing.T, p peer.Peer, id string) {
	t.Helper()
	managedLiveACLCheckPeer(t, p, id, false)
	policy, capable := secureservice.CtxManagedReadPolicy(p.Context())
	require.False(t, capable, "policy-off SDK must not negotiate the managed policy")
	require.Empty(t, policy)
}

func encryptedTreePickPeers(t *testing.T, ctx context.Context, owner *sdk.SDK, ids []string) map[string]peer.Peer {
	t.Helper()
	out := make(map[string]peer.Peer, len(ids))
	for _, id := range ids {
		p, err := owner.PoolInternal().Pick(ctx, id) // no dial
		managedLiveACLNoError(t, err, "original-tree-peer-cache")
		encryptedTreePolicyOffPeer(t, p, id)
		out[id] = p
	}
	return out
}

func encryptedTreeRounds(t *testing.T, sp space.Space, ids []string) []encryptedTreeRound {
	t.Helper()
	var out []encryptedTreeRound
	for _, round := range sp.Debug().Space().Peers {
		require.Contains(t, ids, round.PeerId, "only configured Trees may supply head-sync")
		if round.LastErr != "" {
			t.Fatalf("native head-sync error: digest=%s", managedLiveACLHash([]byte(round.LastErr)))
		}
		require.False(t, round.LastSyncAt.IsZero())
		out = append(out, encryptedTreeRound{PeerID: round.PeerId, CompletedAtNS: round.LastSyncAt.UnixNano(),
			New: round.New, Changed: round.Changed})
	}
	sort.Slice(out, func(i, j int) bool { return out[i].PeerID < out[j].PeerID })
	return out
}

func encryptedTreeRequireStable(t *testing.T, ctx context.Context, owner *sdk.SDK, sp space.Space, ids []string,
	expected map[string]peer.Peer, rounds []encryptedTreeRound, receipt *managedLiveACLReceipt) {
	t.Helper()
	encryptedTreeNoDirectPeers(t, owner)
	for _, id := range ids {
		previous := expected[id]
		p, err := owner.PoolInternal().Pick(ctx, id) // never redial for evidence
		if err != nil || p == nil || previous == nil || previous.IsClosed() || p.IsClosed() || p != previous {
			receipt.Public["warmSubscriptionAttribution"] = "unqualified_peer_replaced_or_closed"
			t.Fatal("warm subscription cannot be attributed across a peer change")
		}
		policy, capable := secureservice.CtxManagedReadPolicy(p.Context())
		if capable || policy != "" {
			receipt.Public["warmSubscriptionAttribution"] = "unqualified_policy_changed"
			t.Fatal("policy-off connection changed during warm subscription window")
		}
	}
	if managedLiveACLJSONHash(encryptedTreeRounds(t, sp, ids)) != managedLiveACLJSONHash(rounds) {
		receipt.Public["warmSubscriptionAttribution"] = "unqualified_completed_head_sync_round"
		t.Fatal("head-sync round changed during warm window; eventual materialization does not qualify subscription attribution")
	}
}

// The account's original derived index root is content-addressed, not signed.
// Its captured non-root frontier changes must still pass the original CID and
// signature verifier and carry encrypted data with a nonempty ReadKeyId.
func encryptedTreePublishAccountIndex(t *testing.T, ctx context.Context, owner *sdk.SDK,
	treeIDs []string, spaceID, accountID string, receipt *managedLiveACLReceipt) {
	t.Helper()
	receipt.Phase = "account-index-publication-before-writer-close"
	started := time.Now()
	proof := map[string]any{
		"startedAt": started.UTC(), "state": "awaiting_original_index_convergence",
		"rootKind": "original_derived_cid_root", "completedTreeCount": 0,
	}
	receipt.Public["accountIndexPublication"] = proof
	defer func() { proof["elapsedMilliseconds"] = time.Since(started).Milliseconds() }()
	publishCtx, cancel := context.WithTimeout(ctx, 90*time.Second)
	defer cancel()
	managedLiveACLNoError(t, owner.Spaces().WaitListSynced(publishCtx), "writer-original-account-index-convergence")
	// Confirm the intended row through the original public service before
	// freezing its native index frontier. Never construct or inject a row.
	indexed, err := owner.Spaces().Get(publishCtx, spaceID)
	managedLiveACLNoError(t, err, "writer-original-indexed-space")
	require.Equal(t, spaceID, indexed.Id())
	techID, indexID := owner.TechSpaceId(), owner.Spaces().SpaceIndexObjectId()
	require.NotEmpty(t, techID)
	require.NotEmpty(t, indexID)
	tech, err := owner.Spaces().Get(publishCtx, techID)
	managedLiveACLNoError(t, err, "writer-original-tech-space")
	require.Equal(t, techID, tech.Id())
	require.Equal(t, indexID, tech.SpaceIndexObjectId())
	frozenHeads := encryptedTreeObjectHeads(t, publishCtx, tech, indexID)
	for i, head := range frozenHeads {
		require.NotEmpty(t, head)
		require.NotEqual(t, indexID, head, "account index must contain signed non-root changes")
		if i != 0 {
			require.NotEqual(t, frozenHeads[i-1], head)
		}
	}
	proof["techSpaceID"], proof["indexObjectID"] = techID, indexID
	proof["frozenNativeHeads"] = append([]string(nil), frozenHeads...)
	proof["localOriginalIndexRowConfirmed"] = true
	proof["state"] = "awaiting_each_original_tree"
	observations := make([]encryptedTreeRawObservation, 0, len(treeIDs))
	for _, treeID := range treeIDs {
		var observed encryptedTreeRawObservation
		managedLiveACLAwait(t, publishCtx, "original-account-index-tree-publication", func(attempt context.Context) bool {
			if err := tech.SyncHeads(attempt); err != nil {
				return false
			}
			p, err := owner.PoolInternal().Get(attempt, treeID)
			if err != nil {
				return false
			}
			encryptedTreePolicyOffPeer(t, p, treeID)
			observed, err = encryptedTreeObserveRawWithRoot(attempt, p, techID, indexID, accountID,
				frozenHeads, []string{spaceID}, encryptedTreeAccountIndexRoot)
			return err == nil
		})
		if len(observations) != 0 {
			require.Equal(t, observations[0].RootSHA256, observed.RootSHA256)
			require.Equal(t, observations[0].Encrypted, observed.Encrypted,
				"each Tree must hold the exact frozen signed index changes")
		}
		observations = append(observations, observed)
		proof["treeObservations"] = append([]encryptedTreeRawObservation(nil), observations...)
		proof["completedTreeCount"] = len(observations)
	}
	require.Len(t, observations, 3)
	// Later metadata can advance the account index; it cannot replace the
	// captured comparison heads or erase the exact signed records proved above.
	proof["state"] = "captured_signed_index_heads_present_on_each_original_tree"
	proof["completedAt"] = time.Now().UTC()
}

func encryptedTreeAwaitColdSpace(t *testing.T, ctx context.Context, owner *sdk.SDK,
	spaceID string, receipt *managedLiveACLReceipt) space.Space {
	t.Helper()
	started := time.Now()
	proof := map[string]any{
		"startedAt": started.UTC(), "state": "awaiting_original_space_get",
		"budgetMilliseconds": int64(30_000), "retryIntervalMilliseconds": int64(250),
		"attempts": 0, "retryAttempts": 0, "unknownSpaceResults": 0, "originalColdSyncRounds": 0,
	}
	receipt.Public["coldSpaceAdmission"] = proof
	defer func() { proof["elapsedMilliseconds"] = time.Since(started).Milliseconds() }()
	coldCtx, cancel := context.WithTimeout(ctx, 30*time.Second)
	defer cancel()
	attempts, unknownResults, rounds := 0, 0, 0
	for {
		attempts++
		proof["attempts"] = attempts
		proof["retryAttempts"] = attempts - 1
		sp, err := owner.Spaces().Get(coldCtx, spaceID)
		if err == nil {
			if coldCtx.Err() != nil {
				proof["state"] = "failed_original_space_get_deadline"
				managedLiveACLNoError(t, coldCtx.Err(), "receiver-original-space-get-deadline")
				return nil
			}
			require.NotNil(t, sp)
			require.Equal(t, spaceID, sp.Id())
			proof["state"] = "original_space_get_succeeded"
			proof["completedAt"] = time.Now().UTC()
			return sp
		}
		if !errors.Is(err, space.ErrSpaceUnknown) {
			proof["state"] = "failed_nonretryable_original_error"
			managedLiveACLNoError(t, err, "receiver-original-space-get")
			return nil
		}
		unknownResults++
		proof["unknownSpaceResults"] = unknownResults
		timer := time.NewTimer(250 * time.Millisecond)
		select {
		case <-coldCtx.Done():
			timer.Stop()
			proof["state"] = "failed_original_space_unknown_deadline"
			managedLiveACLNoError(t, coldCtx.Err(), "receiver-original-space-get-deadline")
			return nil
		case <-timer.C:
		}
		// Cold setup only. No use of this helper or refresh in the warm
		// subscription window, and no retry of any other original error.
		rounds++
		proof["originalColdSyncRounds"] = rounds
		if err := owner.Spaces().SyncSpaceList(coldCtx); err != nil {
			proof["state"] = "failed_original_cold_sync"
			managedLiveACLNoError(t, err, "receiver-original-cold-space-index-sync")
			return nil
		}
	}
}

func encryptedTreeReadBlock(t *testing.T, ctx context.Context, sp space.Space, objectID, blockID, text string) editor.Block {
	t.Helper()
	block, err := editor.Get(ctx, sp, objectID, editor.Dataset, blockID)
	managedLiveACLNoError(t, err, "original-encrypted-block-read")
	require.Equal(t, blockID, block.Id)
	require.Equal(t, editor.TypeParagraph, block.Type)
	if block.Text != text {
		t.Fatal("original authorized SDK plaintext does not match the immutable synthetic input")
	}
	return block
}

func encryptedTreeAwaitBlock(t *testing.T, ctx context.Context, sp space.Space, objectID, blockID, text string) {
	t.Helper()
	managedLiveACLAwait(t, ctx, "fresh-encrypted-native-materialization", func(attempt context.Context) bool {
		// Initial cold materialization only. Never used in the warm interval.
		block, err := editor.Get(attempt, sp, objectID, editor.Dataset, blockID)
		return err == nil && block.Id == blockID && block.Type == editor.TypeParagraph && block.Text == text
	})
}

func encryptedTreeObjectHeads(t *testing.T, ctx context.Context, sp space.Space, objectID string) []string {
	t.Helper()
	debug, err := sp.Debug().Object(ctx, objectID)
	managedLiveACLNoError(t, err, "original-encrypted-object-frontier")
	require.Equal(t, objectID, debug.ObjectId)
	heads := append([]string(nil), debug.Heads...)
	sort.Strings(heads)
	require.NotEmpty(t, heads)
	return heads
}

func encryptedTreeAwaitRaw(t *testing.T, ctx context.Context, owner *sdk.SDK, sp space.Space, treeIDs []string,
	objectID, accountID string, required []string, plaintexts []string) []encryptedTreeRawObservation {
	t.Helper()
	var out []encryptedTreeRawObservation
	for _, id := range treeIDs {
		var observed encryptedTreeRawObservation
		managedLiveACLAwait(t, ctx, "original-encrypted-tree-custody", func(attempt context.Context) bool {
			if err := sp.SyncHeads(attempt); err != nil {
				return false
			}
			p, err := owner.PoolInternal().Get(attempt, id)
			if err != nil {
				return false
			}
			encryptedTreePolicyOffPeer(t, p, id)
			observed, err = encryptedTreeObserveRaw(attempt, p, sp.Id(), objectID, accountID, required, plaintexts)
			return err == nil
		})
		out = append(out, observed)
	}
	for _, item := range out[1:] {
		require.Equal(t, out[0].RootSHA256, item.RootSHA256)
		require.Equal(t, out[0].RecordsSHA256, item.RecordsSHA256)
		require.Equal(t, out[0].Encrypted, item.Encrypted)
	}
	return out
}

// This is a test-local read observer using the unchanged generated native
// client/request/response and original CID/signature decoder. It supplies no
// server, transport adapter, symmetric read key, alternate decryption or store.
type encryptedTreeRootKind uint8

const (
	encryptedTreeDocumentRoot encryptedTreeRootKind = iota
	encryptedTreeAccountIndexRoot
)

func encryptedTreeObserveRaw(ctx context.Context, p peer.Peer, spaceID, objectID, accountID string,
	required []string, plaintexts []string) (encryptedTreeRawObservation, error) {
	return encryptedTreeObserveRawWithRoot(ctx, p, spaceID, objectID, accountID,
		required, plaintexts, encryptedTreeDocumentRoot)
}

func encryptedTreeObserveRawWithRoot(ctx context.Context, p peer.Peer, spaceID, objectID, accountID string,
	required []string, plaintexts []string, rootKind encryptedTreeRootKind) (encryptedTreeRawObservation, error) {
	out := encryptedTreeRawObservation{managedLiveACLRawWitness: managedLiveACLRawWitness{PeerID: p.Id(), ObjectID: objectID}}
	if rootKind != encryptedTreeDocumentRoot && rootKind != encryptedTreeAccountIndexRoot {
		return out, errors.New("unsupported encrypted observation root kind")
	}
	request, err := synctree.NewRequest(p.Id(), spaceID, objectID, nil, nil, nil).Proto()
	if err != nil {
		return out, err
	}
	wanted := make(map[string]bool, len(required))
	for _, id := range required {
		if id == "" || wanted[id] {
			return out, errors.New("invalid encrypted observation selection")
		}
		wanted[id] = true
	}
	records := map[string]string{}
	selected := map[string]encryptedTreeCipherRecord{}
	err = p.DoDrpc(ctx, func(conn drpc.Conn) error {
		stream, callErr := spacesyncproto.NewDRPCSpaceSyncClient(conn).
			ObjectSyncRequestStream(ctx, request.(*spacesyncproto.ObjectSyncMessage))
		if callErr != nil {
			return callErr
		}
		defer stream.Close()
		for {
			message, recvErr := stream.Recv()
			if errors.Is(recvErr, io.EOF) {
				return nil
			}
			if recvErr != nil {
				return recvErr
			}
			out.MessageCount++
			out.PayloadBytes += len(message.Payload)
			if out.MessageCount > 64 || out.PayloadBytes > 8<<20 {
				return errors.New("bounded encrypted raw observation exceeded")
			}
			var response treeresponse.Response
			if err := response.SetProtoMessage(message); err != nil {
				return err
			}
			if response.SpaceId != spaceID || response.ObjectId != objectID || response.Root == nil ||
				response.Root.Id != objectID || len(response.Root.RawChange) == 0 {
				return errors.New("encrypted raw scope or root differs")
			}
			rootHash := managedLiveACLHash(response.Root.RawChange)
			if out.RootSHA256 != "" && out.RootSHA256 != rootHash {
				return errors.New("encrypted root changed within stream")
			}
			out.RootSHA256 = rootHash
			decoder := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), response.Root)
			if _, err := decoder.Unmarshall(response.Root, true); err != nil {
				return err
			}
			var signedRoot treechangeproto.RawTreeChange
			if err := signedRoot.UnmarshalVT(response.Root.RawChange); err != nil {
				return err
			}
			var root treechangeproto.RootChange
			if err := root.UnmarshalVT(signedRoot.Payload); err != nil {
				return err
			}
			if root.SpaceId != spaceID {
				return errors.New("encrypted root scope differs")
			}
			switch rootKind {
			case encryptedTreeDocumentRoot:
				if root.IsDerived || len(signedRoot.Signature) == 0 {
					return errors.New("ordinary encrypted root identity differs")
				}
			case encryptedTreeAccountIndexRoot:
				if !root.IsDerived || len(signedRoot.Signature) != 0 {
					return errors.New("original derived account-index root identity differs")
				}
			}
			out.RootChangeType = root.ChangeType
			out.Heads = append([]string(nil), response.Heads...)
			sort.Strings(out.Heads)
			for _, raw := range response.Changes {
				if raw == nil || raw.Id == "" || len(raw.RawChange) == 0 {
					return errors.New("empty encrypted native record")
				}
				if _, duplicate := records[raw.Id]; duplicate {
					return errors.New("duplicate encrypted native record")
				}
				records[raw.Id] = managedLiveACLHash(raw.RawChange)
				decoded, err := decoder.Unmarshall(raw, true)
				if err != nil {
					return err
				}
				if !wanted[raw.Id] {
					continue
				}
				if raw.Id == objectID || decoded.IsDerived || decoded.ReadKeyId == "" || len(decoded.Data) == 0 ||
					len(decoded.Signature) == 0 || decoded.Identity == nil || decoded.Identity.Account() != accountID {
					return errors.New("requested native change is not encrypted under the original account")
				}
				for _, plaintext := range plaintexts {
					if plaintext == "" || bytes.Contains(raw.RawChange, []byte(plaintext)) || bytes.Contains(decoded.Data, []byte(plaintext)) {
						return errors.New("synthetic plaintext exposed in encrypted native record")
					}
				}
				selected[raw.Id] = encryptedTreeCipherRecord{
					ChangeID: raw.Id, RawSHA256: records[raw.Id], CipherSHA256: managedLiveACLHash(decoded.Data),
					ReadKeyID: decoded.ReadKeyId, SignerAccount: decoded.Identity.Account(), CIDAndSignatureVerified: true,
				}
			}
		}
	})
	if err != nil {
		return out, err
	}
	if out.MessageCount == 0 || len(records) == 0 || len(out.Heads) == 0 || len(selected) != len(wanted) {
		return out, errors.New("incomplete encrypted native transfer")
	}
	for id := range records {
		out.RecordIDs = append(out.RecordIDs, id)
	}
	sort.Strings(out.RecordIDs)
	rows := make([][2]string, 0, len(records))
	for _, id := range out.RecordIDs {
		rows = append(rows, [2]string{id, records[id]})
	}
	out.RecordsSHA256 = managedLiveACLJSONHash(rows)
	for _, id := range required {
		out.Encrypted = append(out.Encrypted, selected[id])
	}
	return out, nil
}
