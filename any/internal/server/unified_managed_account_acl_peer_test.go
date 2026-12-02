//go:build mobile && pinkha_managed_live_acl_acceptance

package server

// This opt-in fixture uses an already running, receipt-pinned original local
// network. It never starts services, creates credentials on disk, supplies an
// ACL implementation to an SDK, or changes production authorization flags.
// See Tools/ManagedDocuments/Native/ManagedNetworkAuthorization/LIVE-ACL.md.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/url"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"

	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/managedread"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/acl/syncacl"
	aclresponse "github.com/anyproto/any-sync/commonspace/object/acl/syncacl/response"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree"
	treeresponse "github.com/anyproto/any-sync/commonspace/object/tree/synctree/response"
	"github.com/anyproto/any-sync/commonspace/spacesyncproto"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/coordinator/coordinatorproto"
	"github.com/anyproto/any-sync/net/peer"
	"github.com/anyproto/any-sync/net/rpc/rpcerr"
	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/nodeconf"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
	"gopkg.in/yaml.v3"
	"storj.io/drpc"
)

const managedLiveACLDeploymentContract = "pinkha-managed-live-acl-deployment-v1"

type managedLiveACLNode struct {
	PeerID            string   `json:"peerID"`
	Role              string   `json:"role"`
	Addresses         []string `json:"addresses"`
	ProcessID         int      `json:"processID"`
	ProcessStartTicks uint64   `json:"processStartTicks"`
	ExecutableSHA256  string   `json:"executableSHA256"`
}

// These public deployment fields are custody evidence, not remote attestation.
// Runtime admission still requires the actual original authenticated transport,
// managed policy claim, native serving ACL and native responsible-node check.
type managedLiveACLDeployment struct {
	Contract               string               `json:"contract"`
	State                  string               `json:"state"`
	ClientConfigSHA256     string               `json:"clientConfigSHA256"`
	ConfigurationID        string               `json:"configurationID"`
	NetworkID              string               `json:"networkID"`
	Epoch                  uint64               `json:"epoch"`
	NativeSourceCommit     string               `json:"nativeSourceCommit"`
	SharedSyncSourceCommit string               `json:"sharedSyncSourceCommit"`
	SharedSyncTree         string               `json:"sharedSyncTree,omitempty"`
	NodeSourceCommit       string               `json:"nodeSourceCommit"`
	CoordinatorCommit      string               `json:"coordinatorCommit"`
	ConsensusCommit        string               `json:"consensusCommit"`
	Nodes                  []managedLiveACLNode `json:"nodes"`
	MongoReadiness         json.RawMessage      `json:"mongoReadiness,omitempty"`
}

type managedLiveACLRawWitness struct {
	PeerID        string   `json:"peerID"`
	ObjectID      string   `json:"objectID"`
	RootSHA256    string   `json:"rootSHA256"`
	RecordsSHA256 string   `json:"recordsSHA256"`
	Heads         []string `json:"heads"`
	RecordIDs     []string `json:"recordIDs"`
	MessageCount  int      `json:"messageCount"`
	PayloadBytes  int      `json:"payloadBytes"`
}

type managedLiveACLReceipt struct {
	Contract                        string         `json:"contract"`
	Selection                       string         `json:"selection"`
	Topology                        string         `json:"topology"`
	StartedAt                       time.Time      `json:"startedAt"`
	FinishedAt                      time.Time      `json:"finishedAt"`
	Status                          string         `json:"status"`
	Phase                           string         `json:"phase"`
	DeploymentSHA256                string         `json:"deploymentSHA256"`
	ClientSHA256                    string         `json:"clientSHA256"`
	Public                          map[string]any `json:"public"`
	SyntheticStateRetained          bool           `json:"syntheticStateRetained"`
	RemoteDurabilityAcknowledgement bool           `json:"remoteDurabilityAcknowledgement"`
}

func TestUnifiedManagedAccountACLRevocationAcrossPeers(t *testing.T) {
	// Deliberately no Parallel, Skip, staging endpoint or local.yml fallback.
	deployment, conf, nodeYAML, deploymentHash := managedLiveACLPreflight(t)
	evidenceRoot := os.Getenv("PINKHA_MANAGED_ACL_EVIDENCE_DIR")
	require.True(t, filepath.IsAbs(evidenceRoot), "explicit absolute evidence directory required")
	info, err := os.Stat(evidenceRoot)
	managedLiveACLNoError(t, err, "evidence-parent")
	require.True(t, info.IsDir(), "evidence parent must already exist")
	runDir, err := os.MkdirTemp(evidenceRoot, "native-live-acl-")
	managedLiveACLNoError(t, err, "private-run-directory")
	stateDir := filepath.Join(runDir, "native")
	managedLiveACLNoError(t, os.Mkdir(stateDir, 0700), "private-native-directory")
	receipt := managedLiveACLReceipt{Contract: "pinkha-managed-live-acl-result-v1",
		Selection: t.Name(), Topology: "configured-tree-only", StartedAt: time.Now().UTC(),
		Phase: "open-original-owners", DeploymentSHA256: deploymentHash,
		ClientSHA256: managedLiveACLHash(nodeYAML), Public: map[string]any{
			"configurationID": conf.Id, "networkID": conf.NetworkId, "epoch": conf.Epoch,
			"nativeSourceCommit":     deployment.NativeSourceCommit,
			"sharedSyncSourceCommit": deployment.SharedSyncSourceCommit,
			"nodeSourceCommit":       deployment.NodeSourceCommit,
		}}
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Minute)
	owners := make([]*sdk.SDK, 4) // administrator, managed M1, managed M2, foreign F
	identities := make([]unifiedPeerIdentity, 4)
	t.Cleanup(func() {
		for i := range owners {
			if owners[i] != nil {
				if closeErr := owners[i].Close(); closeErr != nil {
					t.Errorf("original owner %d close failed: type=%T digest=%s", i, closeErr, managedLiveACLHash([]byte(closeErr.Error())))
				}
				owners[i] = nil
			}
		}
		cancel()
		// Auth bytes were never passed to argv/env/receipt or a second store.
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
		// The first live-network gate retains its private synthetic databases
		// on either outcome. The evidence owner archives/cleans them separately;
		// a receipt-write failure must not destroy the original native state.
		raw, encodeErr := json.MarshalIndent(receipt, "", "  ")
		if encodeErr == nil {
			encodeErr = os.WriteFile(filepath.Join(runDir, "RESULT.json"), append(raw, '\n'), 0600)
		}
		if encodeErr != nil {
			t.Errorf("public result receipt failed: %T; retained path=%s", encodeErr, runDir)
		}
		t.Logf("synthetic native evidence: %s (status=%s)", runDir, receipt.Status)
	})
	key := func() []byte {
		_, secret, keyErr := ed25519.GenerateKey(rand.Reader)
		managedLiveACLNoError(t, keyErr, "synthetic-key-generation")
		return secret
	}
	identities[0] = unifiedPeerIdentity{account: key(), device: key()}
	identities[1] = unifiedPeerIdentity{account: key(), device: key()}
	identities[2] = unifiedPeerIdentity{account: identities[1].account, device: key()}
	identities[3] = unifiedPeerIdentity{account: key(), device: key()}
	openOwner := func(index int) {
		t.Helper()
		require.Nil(t, owners[index], "close and await the original owner before reopening")
		off := false
		owner, openErr := sdk.Open(ctx, sdkconfig.Config{
			Storage: sdkconfig.Storage{DataDir: filepath.Join(stateDir, strconv.Itoa(index)), Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeYAML, ManagedReadPolicy: sdkconfig.ManagedReadPolicyV1},
			P2P:     sdkconfig.P2P{Enabled: &off, LocalDiscovery: &off, Global: sdkconfig.GlobalP2P{Enabled: &off}},
			Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
		}, identities[index])
		managedLiveACLNoError(t, openErr, "sdk-open")
		owners[index] = owner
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
	for i := range owners {
		openOwner(i)
	}
	adminID, managedID, foreignID := owners[0].Account().Id(), owners[1].Account().Id(), owners[3].Account().Id()
	require.Equal(t, managedID, owners[2].Account().Id())
	require.NotEqual(t, owners[1].PeerId(), owners[2].PeerId())
	require.NotEqual(t, adminID, managedID)
	require.NotEqual(t, foreignID, managedID)
	require.NotEqual(t, foreignID, adminID)
	receipt.Public["accounts"] = []string{adminID, managedID, foreignID}
	receipt.Public["devices"] = []string{owners[0].PeerId(), owners[1].PeerId(), owners[2].PeerId(), owners[3].PeerId()}
	adminKeys := managedLiveACLKeys(t, identities[0])
	managedKeys := managedLiveACLKeys(t, identities[1])
	foreignKeys := managedLiveACLKeys(t, identities[3])
	treeIDs := managedLiveACLTreeIDs(conf)
	for _, owner := range owners {
		managedLiveACLCheckConfiguration(t, ctx, owner, conf)
	}

	receipt.Phase = "administrator-space-and-native-canary"
	adminSpace, err := owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 synthetic native network ACL"})
	managedLiveACLNoError(t, err, "original-space-create")
	spaceID := adminSpace.Id()
	receipt.Public["spaceID"] = spaceID
	newInput := func(sourceID, paragraph string) space.ManagedSourceInput {
		return space.ManagedSourceInput{
			Source: space.ManagedSourceKey{ProviderID: "pro02.original-network-acceptance", WorkspaceID: "shared/מרחב/e\u0301",
				SourceNamespace: "original-synthetic-source-account", SourceID: sourceID},
			OperationID: "native-live/" + uuid.NewString(), Title: "מקור מקורי וסמכות רשת",
			Paragraph: paragraph, PayloadHash: managedLiveACLHash([]byte("complete synthetic input:" + sourceID + ":" + paragraph)),
			SourceHash: managedLiveACLHash([]byte(paragraph)),
		}
	}
	canaryInput := newInput("administrator-canary", "רק מנהל לפני ההרשאה")
	canary, err := space.CommitManagedSource(ctx, adminSpace, canaryInput)
	managedLiveACLNoError(t, err, "administrator-original-canary")
	require.Equal(t, adminID, canary.Identity.Scope.AccountID)
	require.Equal(t, "signedLocalCommit", canary.Acknowledgement)
	require.NotEmpty(t, canary.ChangeID)
	receipt.Public["canaryObjectID"] = canary.Reference.ObjectID
	// Original MakeShareable/consensus are reached by CreateInvite, not faked.
	invite, err := adminSpace.ACL().CreateInvite(ctx)
	managedLiveACLNoError(t, err, "original-create-invite")
	inviteToken, err := space.EncodeInvite(invite)
	managedLiveACLNoError(t, err, "original-encode-invite")

	// Capture the actual original ACL root via the serving node. The deprecated
	// AclGetRecords RPC proxies coordinator and is deliberately NOT used below.
	var aclRoot *consensusproto.RawRecordWithId
	managedLiveACLAwait(t, ctx, "native-space-push", func(attempt context.Context) bool {
		_ = adminSpace.SyncHeads(attempt)
		var pull *spacesyncproto.SpacePullResponse
		p, getErr := owners[0].PoolInternal().Get(attempt, treeIDs[0])
		if getErr != nil {
			return false
		}
		getErr = p.DoDrpc(attempt, func(conn drpc.Conn) error {
			var callErr error
			pull, callErr = spacesyncproto.NewDRPCSpaceSyncClient(conn).SpacePull(attempt, &spacesyncproto.SpacePullRequest{Id: spaceID})
			return callErr
		})
		if getErr != nil || pull == nil || pull.Payload == nil || pull.Payload.SpaceHeader == nil ||
			pull.Payload.SpaceHeader.Id != spaceID || pull.Payload.AclPayloadId == "" || len(pull.Payload.AclPayload) == 0 {
			return false
		}
		aclRoot = &consensusproto.RawRecordWithId{Id: pull.Payload.AclPayloadId, Payload: bytes.Clone(pull.Payload.AclPayload)}
		return true
	})
	receipt.Public["aclID"] = aclRoot.Id
	for _, treeID := range treeIDs {
		managedLiveACLAwaitTree(t, ctx, owners[0], adminSpace, treeID, spaceID, canary.Reference.ObjectID, []string{canary.ChangeID})
	}

	receipt.Phase = "pending-join-native-denial"
	joined, joinErr := owners[1].Spaces().Join(ctx, space.JoinRequest{Invite: inviteToken, Metadata: space.AccountMetadata{Name: "PRO02 synthetic managed account"}})
	inviteToken = "" // never placed in evidence; original invite private key remains memory-only
	require.Nil(t, joined)
	require.ErrorIs(t, joinErr, space.ErrJoinPending)
	_, pendingErr := owners[1].Spaces().Get(ctx, spaceID)
	require.ErrorIs(t, pendingErr, space.ErrSpaceNotAccepted)
	var requestID string
	managedLiveACLAwait(t, ctx, "signed-join-request", func(attempt context.Context) bool {
		_ = adminSpace.SyncHeads(attempt)
		requests, readErr := adminSpace.Members().JoinRequests(attempt)
		if readErr != nil {
			return false
		}
		for _, request := range requests {
			if request.Identity == managedID {
				requestID = request.RecordId
				return requestID != ""
			}
		}
		return false
	})
	for _, treeID := range treeIDs {
		managedLiveACLWaitFrontier(t, ctx, owners[0], adminSpace, treeID, spaceID, conf.NetworkId, aclRoot, "", adminKeys, managedKeys, false)
		for _, index := range []int{1, 3} {
			p := managedLiveACLPeer(t, ctx, owners[index], treeID, true)
			managedLiveACLAssertDenied(t, ctx, p, spaceID, canary.Reference.ObjectID)
		}
	}
	receipt.Public["pendingJoinRawDeniedNodes"] = treeIDs

	receipt.Phase = "actual-consensus-writer-grant"
	managedLiveACLNoError(t, adminSpace.ACL().AcceptRequest(ctx, requestID, space.PermissionWriter), "original-accept-writer")
	grantHead := managedLiveACLHead(t, ctx, adminSpace, adminID, conf.NetworkId)
	receipt.Public["grantACLHead"] = grantHead
	var managedSpaces [2]space.Space
	for i := range managedSpaces {
		index := i + 1
		managedLiveACLAwait(t, ctx, "accepted-original-space", func(attempt context.Context) bool {
			_ = owners[index].Spaces().SyncSpaceList(attempt)
			sp, getErr := owners[index].Spaces().Get(attempt, spaceID)
			if getErr != nil {
				return false
			}
			me, readErr := sp.Members().Me(attempt)
			if readErr != nil || me.Identity != managedID || me.Permission != space.PermissionWriter || me.Status != space.MemberStatusActive {
				return false
			}
			managedSpaces[i] = sp
			return true
		})
	}
	// Retain the actual native Peer handles used before revocation. A client
	// closing its local Space is not accepted as server ACL-denial evidence.
	heldM1 := make(map[string]peer.Peer)
	for _, treeID := range treeIDs {
		managedLiveACLWaitFrontier(t, ctx, owners[0], adminSpace, treeID, spaceID, conf.NetworkId, aclRoot, grantHead, adminKeys, managedKeys, true)
		heldM1[treeID] = managedLiveACLPeer(t, ctx, owners[1], treeID, true)
		_, err = managedLiveACLReadTree(ctx, heldM1[treeID], spaceID, canary.Reference.ObjectID)
		managedLiveACLNoError(t, err, "granted-raw-canary-read")
	}

	receipt.Phase = "managed-origin-create-and-real-tree-transfer"
	input := newInput("managed-original-source", "מסמך מן המקור e\u0301, לפני ניתוק המכשיר")
	created, err := space.CommitManagedSource(ctx, managedSpaces[0], input)
	managedLiveACLNoError(t, err, "managed-source-create")
	require.Equal(t, "committed", created.State)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.Equal(t, managedID, created.Identity.Scope.AccountID)
	require.Equal(t, conf.NetworkId, created.Identity.Scope.NetworkID)
	require.Equal(t, spaceID, created.Identity.Scope.SpaceID)
	require.Equal(t, input.Source, created.Identity.Scope.Key)
	require.NotEmpty(t, created.ChangeID)
	receipt.Public["sourceIdentity"] = created.Identity
	receipt.Public["objectID"] = created.Reference.ObjectID
	receipt.Public["originalInputSHA256"] = managedLiveACLJSONHash(input)
	receipt.Public["originalChangeID"] = created.ChangeID
	receipt.Public["originalFingerprint"] = created.Fingerprint
	managedLiveACLWaitSource(t, ctx, managedSpaces[1], input, created, input.Paragraph)
	for _, treeID := range treeIDs {
		managedLiveACLAwaitTree(t, ctx, owners[1], managedSpaces[0], treeID, spaceID, created.Reference.ObjectID, []string{created.ChangeID})
		managedLiveACLAssertDenied(t, ctx, managedLiveACLPeer(t, ctx, owners[3], treeID, true), spaceID, created.Reference.ObjectID)
	}

	// Stop only M2; M1's genuine new content must pass through the running
	// responsible Tree fleet before the same M2 database/owner is reopened.
	receipt.Phase = "cold-owner-reconnect-with-new-asset-and-source-edit"
	m2PeerID := owners[2].PeerId()
	managedLiveACLNoError(t, owners[2].Close(), "close-original-m2")
	owners[2], managedSpaces[1] = nil, nil
	assetBytes := make([]byte, 65537)
	_, err = rand.Read(assetBytes)
	managedLiveACLNoError(t, err, "synthetic-inline-asset")
	doc, sequence, err := markdown.GetWithSequence(ctx, managedSpaces[0], created.Reference.ObjectID, "editor_blocks")
	managedLiveACLNoError(t, err, "original-editor-asset-cas")
	assets, ok := managedSpaces[0].(space.ManagedDocumentAssets)
	require.True(t, ok)
	upload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "מקור.bin", Mime: "application/octet-stream",
		Size: int64(len(assetBytes)), SHA256: managedLiveACLHash(assetBytes), IfVersion: doc.Version, Consent: true}
	asset, err := assets.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, assetBytes, &sequence)
	managedLiveACLNoError(t, err, "original-inline-asset-append")
	current, err := space.ResolveManagedSource(ctx, managedSpaces[0], input.Source)
	managedLiveACLNoError(t, err, "source-current-native-cas")
	require.NotNil(t, current.CurrentReference)
	updatedInput := input
	updatedInput.OperationID = "native-live/" + uuid.NewString()
	updatedInput.Previous = current.CurrentReference
	updatedInput.Paragraph = "תוכן חדש דרך שרתי Tree בלבד e\u0301"
	updatedInput.SourceHash = managedLiveACLHash([]byte(updatedInput.Paragraph))
	updatedInput.PayloadHash = managedLiveACLHash([]byte("complete updated input:" + updatedInput.Paragraph))
	updated, err := space.CommitManagedSource(ctx, managedSpaces[0], updatedInput)
	managedLiveACLNoError(t, err, "original-source-update")
	require.Equal(t, created.Identity, updated.Identity)
	require.Equal(t, created.Reference.ObjectID, updated.Reference.ObjectID)
	require.Equal(t, "signedLocalCommit", updated.Acknowledgement)
	require.NotEmpty(t, updated.ChangeID)
	for _, treeID := range treeIDs {
		managedLiveACLAwaitTree(t, ctx, owners[1], managedSpaces[0], treeID, spaceID, created.Reference.ObjectID, []string{created.ChangeID, updated.ChangeID})
	}
	openOwner(2)
	require.Equal(t, m2PeerID, owners[2].PeerId())
	require.Equal(t, managedID, owners[2].Account().Id())
	managedLiveACLAwait(t, ctx, "m2-original-space-reopen", func(attempt context.Context) bool {
		_ = owners[2].Spaces().SyncSpaceList(attempt)
		managedSpaces[1], err = owners[2].Spaces().Get(attempt, spaceID)
		return err == nil
	})
	managedLiveACLWaitSource(t, ctx, managedSpaces[1], input, created, updatedInput.Paragraph)
	managedLiveACLWaitSource(t, ctx, managedSpaces[1], updatedInput, updated, updatedInput.Paragraph)
	remoteAssets, ok := managedSpaces[1].(space.ManagedDocumentAssets)
	require.True(t, ok)
	managedLiveACLAwait(t, ctx, "exact-native-asset-transfer", func(attempt context.Context) bool {
		_ = managedSpaces[1].SyncHeads(attempt)
		ref, data, readErr := remoteAssets.ReadManagedAsset(attempt, created.Reference.ObjectID, asset.FileID)
		return readErr == nil && ref == asset && bytes.Equal(data, assetBytes)
	})
	replayedAsset, err := remoteAssets.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, assetBytes, nil)
	managedLiveACLNoError(t, err, "exact-original-asset-reconciliation")
	require.Equal(t, asset, replayedAsset)
	page, err := remoteAssets.ListManagedAssets(ctx, created.Reference.ObjectID, "", space.ManagedAssetMaximumPage)
	managedLiveACLNoError(t, err, "original-asset-page")
	require.Equal(t, []space.ManagedAssetReference{asset}, page.Assets)
	require.Nil(t, page.NextAfterID)
	receipt.Public["asset"] = asset
	receipt.Public["latestChangeID"] = updated.ChangeID

	baseline := make(map[string]managedLiveACLRawWitness)
	for _, treeID := range treeIDs {
		baseline[treeID] = managedLiveACLAwaitTree(t, ctx, owners[1], managedSpaces[0], treeID, spaceID, created.Reference.ObjectID, []string{created.ChangeID, updated.ChangeID})
	}
	receipt.Public["authorizedTreeReads"] = baseline

	// Capture the real current revision while M1 is still an admitted writer.
	// The post-removal attempt must not refresh CAS or replay an old operation.
	beforeRemoval, err := space.ResolveManagedSource(ctx, managedSpaces[0], input.Source)
	managedLiveACLNoError(t, err, "original-source-reference-before-removal")
	require.Equal(t, created.Identity, beforeRemoval.Identity)
	require.Equal(t, "ready", beforeRemoval.CurrentState)
	require.NotNil(t, beforeRemoval.CurrentReference)
	previousBeforeRemoval := *beforeRemoval.CurrentReference
	require.Equal(t, created.Reference.LogicalID, previousBeforeRemoval.LogicalID)
	require.Equal(t, created.Reference.ObjectID, previousBeforeRemoval.ObjectID)
	require.Equal(t, created.Reference.ProjectionID, previousBeforeRemoval.ProjectionID)
	require.NotEmpty(t, previousBeforeRemoval.Revision)
	deniedInput := updatedInput
	deniedInput.OperationID = "native-live/" + uuid.NewString()
	deniedInput.Previous = &previousBeforeRemoval
	deniedInput.Paragraph = "פעולת מקור חדשה שחייבת להידחות אחרי הסרת ההרשאה"
	deniedInput.SourceHash = managedLiveACLHash([]byte(deniedInput.Paragraph))
	deniedInput.PayloadHash = managedLiveACLHash([]byte("complete denied input:" + deniedInput.Paragraph))
	receipt.Public["writerRefusalOriginalInputSHA256"] = managedLiveACLJSONHash(deniedInput)
	receipt.Public["writerRefusalOriginalReference"] = previousBeforeRemoval

	receipt.Phase = "original-signed-removal-and-serving-acl-convergence"
	managedLiveACLNoError(t, adminSpace.ACL().RemoveAccounts(ctx, []string{managedID}), "original-remove-managed-account")
	removalHead := managedLiveACLHead(t, ctx, adminSpace, adminID, conf.NetworkId)
	require.NotEqual(t, grantHead, removalHead)
	receipt.Public["removalACLHead"] = removalHead
	for _, treeID := range treeIDs {
		managedLiveACLWaitFrontier(t, ctx, owners[0], adminSpace, treeID, spaceID, conf.NetworkId, aclRoot, removalHead, adminKeys, managedKeys, false)
		// Same native Peer handle and still-live authenticated policy. Only the
		// signed serving ACL changed; retained/in-flight prior bytes are not erased.
		managedLiveACLCheckPeer(t, heldM1[treeID], treeID, true)
		managedLiveACLAssertDenied(t, ctx, heldM1[treeID], spaceID, created.Reference.ObjectID)
		managedLiveACLAssertDenied(t, ctx, heldM1[treeID], spaceID, canary.Reference.ObjectID)
		managedLiveACLAssertDenied(t, ctx, managedLiveACLPeer(t, ctx, owners[3], treeID, true), spaceID, created.Reference.ObjectID)
		managedLiveACLWaitFrontier(t, ctx, owners[0], adminSpace, treeID, spaceID, conf.NetworkId, aclRoot, removalHead, adminKeys, foreignKeys, false)
	}

	// This is a separate local native-writer proof, not a substitute for the
	// serving Tree ACL/frontier and raw-read denial checked above. The original
	// Me view reads the retained commonspace ACL, including removed tombstones.
	receipt.Phase = "original-native-writer-refusal-after-removal"
	var removedMembership space.Member
	managedLiveACLAwait(t, ctx, "m1-original-membership-removed", func(attempt context.Context) bool {
		_ = managedSpaces[0].SyncHeads(attempt)
		me, readErr := managedSpaces[0].Members().Me(attempt)
		if readErr != nil || me.Identity != managedID || me.Status != space.MemberStatusRemoved || me.Permission != space.PermissionNone {
			return false
		}
		removedMembership = me
		return true
	})
	// Exactly one new mutation request, with the original pre-removal input.
	// No retry/reprepare and no closed/not-found/timeout/CAS surrogate denial.
	deniedResult, writeErr := space.CommitManagedSource(ctx, managedSpaces[0], deniedInput)
	require.True(t, errors.Is(writeErr, list.ErrInsufficientPermissions),
		"the original native writer ACL check must refuse the new operation")
	require.Equal(t, created.Identity, deniedResult.Identity)
	require.Equal(t, deniedInput.OperationID, deniedResult.OperationID)
	require.Empty(t, deniedResult.ChangeID)
	require.Empty(t, deniedResult.EvidenceChangeID)
	require.Empty(t, deniedResult.Acknowledgement)
	require.False(t, deniedResult.Replayed)
	require.Nil(t, deniedResult.CurrentReference)
	receipt.Public["nativeWriterRefusal"] = map[string]any{
		"error": "list.ErrInsufficientPermissions", "operationID": deniedInput.OperationID,
		"localMembershipIdentity": removedMembership.Identity,
		"localMembershipStatus":   removedMembership.Status, "localPermission": removedMembership.Permission,
		"changeID": deniedResult.ChangeID, "acknowledgement": deniedResult.Acknowledgement,
	}
	for _, treeID := range treeIDs {
		adminPeer := managedLiveACLPeer(t, ctx, owners[0], treeID, true)
		after, readErr := managedLiveACLReadTree(ctx, adminPeer, spaceID, created.Reference.ObjectID)
		managedLiveACLNoError(t, readErr, "administrator-positive-control-after-writer-refusal")
		require.Equal(t, baseline[treeID].RootSHA256, after.RootSHA256)
		require.Equal(t, baseline[treeID].RecordsSHA256, after.RecordsSHA256)
		require.Equal(t, baseline[treeID].Heads, after.Heads)
	}

	receipt.Phase = "fresh-original-connection-after-revocation"
	managedLiveACLNoError(t, owners[2].Close(), "close-m2-before-fresh-denial")
	owners[2], managedSpaces[1] = nil, nil
	openOwner(2)
	require.Equal(t, managedID, owners[2].Account().Id())
	require.Equal(t, m2PeerID, owners[2].PeerId())
	for _, treeID := range treeIDs {
		managedLiveACLWaitFrontier(t, ctx, owners[0], adminSpace, treeID, spaceID, conf.NetworkId, aclRoot, removalHead, adminKeys, managedKeys, false)
		managedLiveACLAssertDenied(t, ctx, managedLiveACLPeer(t, ctx, owners[2], treeID, true), spaceID, created.Reference.ObjectID)
	}
	for _, owner := range owners {
		managedLiveACLCheckConfiguration(t, ctx, owner, conf)
		status := owner.P2PStatus()
		require.False(t, status.Enabled)
		require.False(t, status.ListenerStarted)
		require.Zero(t, status.Port)
		require.Empty(t, status.Peers)
		require.False(t, status.Global.Enabled)
		require.False(t, status.Global.RelayConnected)
		require.Empty(t, status.Global.Peers)
		require.False(t, status.Global.Account.Enabled)
	}
	// RuntimeState is local evidence only; all server-denial assertions above
	// were separately joined to that serving Tree's own original ACL stream.
	receipt.Public["deniedTreeIDsAfterServingRemoval"] = treeIDs
	receipt.Phase = "completed-native-tree-acl-gate"
	t.Log("PASS original Tree network: signed pending/grant/removal, source-origin identity, node-only transfer, cold-owner asset/source recovery, exact serving ACL frontier, foreign/revoked raw denial with zero messages, exact local native writer ACL refusal without ACK, unchanged administrator content/frontier, fresh connection denial; no global ACK, process-restart or UI claim")
}

func managedLiveACLNoError(t *testing.T, err error, phase string) {
	t.Helper()
	if err != nil {
		t.Fatalf("%s: error type=%T digest=%s", phase, err, managedLiveACLHash([]byte(err.Error())))
	}
}

func managedLiveACLHash(raw []byte) string {
	digest := sha256.Sum256(raw)
	return hex.EncodeToString(digest[:])
}

func managedLiveACLJSONHash(value any) string {
	raw, err := json.Marshal(value)
	if err != nil {
		panic("bounded public fixture value is not encodable")
	}
	return managedLiveACLHash(raw)
}

func managedLiveACLHex(value string, size int) bool {
	raw, err := hex.DecodeString(value)
	return err == nil && len(raw) == size && hex.EncodeToString(raw) == value
}

func managedLiveACLReadBounded(path string, maximum int64) ([]byte, error) {
	file, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	st, err := file.Stat()
	if err != nil {
		return nil, err
	}
	if !st.Mode().IsRegular() || st.Size() < 1 || st.Size() > maximum {
		return nil, errors.New("fixture input size/type refused")
	}
	raw, err := io.ReadAll(io.LimitReader(file, maximum+1))
	if err == nil && int64(len(raw)) > maximum {
		err = errors.New("fixture input grew beyond bound")
	}
	return raw, err
}

func managedLiveACLPreflight(t *testing.T) (managedLiveACLDeployment, nodeconf.Configuration, []byte, string) {
	t.Helper()
	var deployment managedLiveACLDeployment
	var conf nodeconf.Configuration
	read := func(pathKey, hashKey string) ([]byte, string) {
		path, expected := os.Getenv(pathKey), os.Getenv(hashKey)
		require.True(t, filepath.IsAbs(path), "%s must be an explicit absolute path; missing infrastructure is not a test skip", pathKey)
		require.True(t, managedLiveACLHex(expected, 32), "%s must be an exact lower-case SHA-256", hashKey)
		raw, err := managedLiveACLReadBounded(path, 128<<10)
		managedLiveACLNoError(t, err, "read-pinned-live-input")
		require.Equal(t, expected, managedLiveACLHash(raw), "pinned live input changed")
		return raw, expected
	}
	nodeYAML, configHash := read("PINKHA_MANAGED_ACL_CLIENT_CONFIG", "PINKHA_MANAGED_ACL_CLIENT_CONFIG_SHA256")
	receiptRaw, receiptHash := read("PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT", "PINKHA_MANAGED_ACL_DEPLOYMENT_RECEIPT_SHA256")
	decoder := json.NewDecoder(bytes.NewReader(receiptRaw))
	decoder.DisallowUnknownFields()
	managedLiveACLNoError(t, decoder.Decode(&deployment), "deployment-receipt-decode")
	var trailing any
	require.ErrorIs(t, decoder.Decode(&trailing), io.EOF)
	require.Equal(t, managedLiveACLDeploymentContract, deployment.Contract)
	require.Equal(t, "ready_for_acceptance", deployment.State, "a source-only infrastructure plan is not a live deployment")
	require.Equal(t, configHash, deployment.ClientConfigSHA256)
	require.True(t, managedLiveACLHex(deployment.NativeSourceCommit, 20))
	require.Equal(t, deployment.NativeSourceCommit, deployment.SharedSyncSourceCommit)
	if deployment.SharedSyncTree != "" {
		require.True(t, managedLiveACLHex(deployment.SharedSyncTree, 20))
	}
	require.Equal(t, "c5611f06d1df51473a1bf578c286485a09c0065b", deployment.NodeSourceCommit)
	require.Equal(t, "7948962800b7662dcf4ba0e224bf38fcc5e83877", deployment.CoordinatorCommit)
	require.Equal(t, "9f3486a3e2ba0a50855db4b50c5ef71a3f362ba5", deployment.ConsensusCommit)
	yamlDecoder := yaml.NewDecoder(bytes.NewReader(nodeYAML))
	yamlDecoder.KnownFields(true)
	managedLiveACLNoError(t, yamlDecoder.Decode(&conf), "flattened-original-nodeconf")
	require.ErrorIs(t, yamlDecoder.Decode(&trailing), io.EOF)
	require.NotEmpty(t, conf.Id)
	require.NotEmpty(t, conf.NetworkId)
	require.Equal(t, conf.Id, deployment.ConfigurationID)
	require.Equal(t, conf.NetworkId, deployment.NetworkID)
	require.Equal(t, conf.Epoch, deployment.Epoch)
	require.Len(t, conf.Nodes, 5)
	require.Len(t, deployment.Nodes, 5)
	seenPeers, seenProcesses := map[string]bool{}, map[int]bool{}
	roles := map[string]int{}
	for _, node := range conf.Nodes {
		require.NotEmpty(t, node.PeerId)
		require.False(t, seenPeers[node.PeerId])
		seenPeers[node.PeerId] = true
		require.Len(t, node.Types, 1)
		role := string(node.Types[0])
		require.Contains(t, []string{"tree", "coordinator", "consensus"}, role)
		roles[role]++
		require.NotEmpty(t, node.Addresses)
		for _, address := range node.Addresses {
			managedLiveACLLoopback(t, address)
		}
		var found *managedLiveACLNode
		for i := range deployment.Nodes {
			if deployment.Nodes[i].PeerID == node.PeerId {
				require.Nil(t, found)
				found = &deployment.Nodes[i]
			}
		}
		require.NotNil(t, found)
		require.Equal(t, role, found.Role)
		require.ElementsMatch(t, node.Addresses, found.Addresses)
		require.Greater(t, found.ProcessID, 1)
		require.False(t, seenProcesses[found.ProcessID])
		seenProcesses[found.ProcessID] = true
		require.True(t, managedLiveACLHex(found.ExecutableSHA256, 32))
		require.Greater(t, found.ProcessStartTicks, uint64(0))
		proc := filepath.Join("/proc", strconv.Itoa(found.ProcessID))
		stat, err := os.ReadFile(filepath.Join(proc, "stat"))
		managedLiveACLNoError(t, err, "owned-service-process-stat")
		end := strings.LastIndexByte(string(stat), ')')
		require.Greater(t, end, 0)
		fields := strings.Fields(string(stat)[end+1:])
		require.GreaterOrEqual(t, len(fields), 20)
		startTicks, err := strconv.ParseUint(fields[19], 10, 64) // field 22, following pid and (comm)
		managedLiveACLNoError(t, err, "owned-service-start-ticks")
		require.Equal(t, found.ProcessStartTicks, startTicks)
		binary, err := managedLiveACLReadBounded(filepath.Join(proc, "exe"), 256<<20)
		managedLiveACLNoError(t, err, "owned-service-executable")
		require.Equal(t, found.ExecutableSHA256, managedLiveACLHash(binary))
	}
	require.Equal(t, map[string]int{"tree": 3, "coordinator": 1, "consensus": 1}, roles)
	return deployment, conf, nodeYAML, receiptHash
}

func managedLiveACLLoopback(t *testing.T, address string) {
	t.Helper()
	endpoint := address
	if strings.Contains(address, "://") {
		u, err := url.Parse(address)
		managedLiveACLNoError(t, err, "literal-loopback-endpoint")
		require.Contains(t, []string{"tcp", "quic"}, u.Scheme)
		require.Nil(t, u.User)
		require.Empty(t, u.Path)
		require.Empty(t, u.RawQuery)
		require.Empty(t, u.Fragment)
		endpoint = u.Host
	}
	host, portText, err := net.SplitHostPort(endpoint)
	managedLiveACLNoError(t, err, "literal-loopback-address")
	ip := net.ParseIP(host)
	require.NotNil(t, ip, "DNS, wildcard and public endpoints are refused")
	require.True(t, ip.IsLoopback())
	port, err := strconv.Atoi(portText)
	managedLiveACLNoError(t, err, "loopback-port")
	require.Greater(t, port, 1)
	require.LessOrEqual(t, port, 65535)
}

func managedLiveACLTreeIDs(conf nodeconf.Configuration) []string {
	var ids []string
	for _, node := range conf.Nodes {
		if node.HasType(nodeconf.NodeTypeTree) {
			ids = append(ids, node.PeerId)
		}
	}
	sort.Strings(ids)
	return ids
}

func managedLiveACLCheckPeer(t *testing.T, p peer.Peer, id string, managed bool) {
	t.Helper()
	require.NotNil(t, p)
	require.False(t, p.IsClosed(), "a disconnected service is not ACL denial evidence")
	require.Equal(t, id, p.Id())
	actualID, err := peer.CtxPeerId(p.Context())
	managedLiveACLNoError(t, err, "actual-native-peer-identity")
	require.Equal(t, id, actualID)
	identity, err := peer.CtxPubKey(p.Context())
	managedLiveACLNoError(t, err, "actual-signed-native-account")
	require.NotNil(t, identity)
	require.NotEmpty(t, identity.Account())
	if managed {
		policy, ok := secureservice.CtxManagedReadPolicy(p.Context())
		require.True(t, ok, "stock, legacy or unproven transports cannot count as a managed Tree")
		require.Equal(t, secureservice.ManagedReadPolicyV1, policy)
	}
}

func managedLiveACLPeer(t *testing.T, ctx context.Context, owner *sdk.SDK, id string, managed bool) peer.Peer {
	t.Helper()
	attempt, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	p, err := owner.PoolInternal().Get(attempt, id)
	managedLiveACLNoError(t, err, "original-peer-pool-get")
	managedLiveACLCheckPeer(t, p, id, managed)
	return p
}

func managedLiveACLCheckConfiguration(t *testing.T, ctx context.Context, owner *sdk.SDK, conf nodeconf.Configuration) {
	t.Helper()
	var coordinatorID string
	for _, node := range conf.Nodes {
		if node.HasType(nodeconf.NodeTypeCoordinator) {
			coordinatorID = node.PeerId
		}
	}
	p := managedLiveACLPeer(t, ctx, owner, coordinatorID, false)
	attempt, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	var response *coordinatorproto.NetworkConfigurationResponse
	err := p.DoDrpc(attempt, func(conn drpc.Conn) error {
		var callErr error
		response, callErr = coordinatorproto.NewDRPCCoordinatorClient(conn).NetworkConfiguration(attempt, &coordinatorproto.NetworkConfigurationRequest{})
		return callErr
	})
	managedLiveACLNoError(t, err, "authenticated-original-network-configuration")
	require.NotNil(t, response)
	require.Equal(t, conf.Id, response.ConfigurationId)
	require.Equal(t, conf.NetworkId, response.NetworkId)
	require.Equal(t, conf.Epoch, response.Epoch)
	require.Len(t, response.Nodes, len(conf.Nodes))
	roles := map[nodeconf.NodeType]coordinatorproto.NodeType{
		nodeconf.NodeTypeTree:        coordinatorproto.NodeType_TreeAPI,
		nodeconf.NodeTypeCoordinator: coordinatorproto.NodeType_CoordinatorAPI,
		nodeconf.NodeTypeConsensus:   coordinatorproto.NodeType_ConsensusAPI,
	}
	for _, expected := range conf.Nodes {
		var found *coordinatorproto.Node
		for _, node := range response.Nodes {
			if node.PeerId == expected.PeerId {
				require.Nil(t, found)
				found = node
			}
		}
		require.NotNil(t, found)
		require.ElementsMatch(t, expected.Addresses, found.Addresses)
		require.Equal(t, []coordinatorproto.NodeType{roles[expected.Types[0]]}, found.Types)
	}
}

func managedLiveACLKeys(t *testing.T, identity unifiedPeerIdentity) *accountdata.AccountKeys {
	t.Helper()
	device, err := crypto.UnmarshalEd25519PrivateKey(identity.device)
	managedLiveACLNoError(t, err, "same-original-device-key")
	account, err := crypto.UnmarshalEd25519PrivateKey(identity.account)
	managedLiveACLNoError(t, err, "same-original-account-key")
	return accountdata.New(device, account)
}

func managedLiveACLAwait(t *testing.T, parent context.Context, phase string, read func(context.Context) bool) {
	t.Helper()
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	ticker := time.NewTicker(250 * time.Millisecond)
	defer ticker.Stop()
	for {
		attempt, end := context.WithTimeout(ctx, 8*time.Second)
		ready := read(attempt)
		end()
		if ready {
			return
		}
		select {
		case <-ctx.Done():
			t.Fatalf("bounded original network observation did not converge: %s", phase)
		case <-ticker.C:
		}
	}
}

func managedLiveACLHead(t *testing.T, ctx context.Context, sp space.Space, accountID, networkID string) string {
	t.Helper()
	provider, ok := sp.(space.RuntimeStateProvider)
	require.True(t, ok)
	state, err := provider.RuntimeState(ctx)
	managedLiveACLNoError(t, err, "original-local-runtime-acl-frontier")
	require.Equal(t, accountID, state.Scope.AccountID)
	require.Equal(t, networkID, state.Scope.NetworkID)
	require.Equal(t, sp.Id(), state.Scope.SpaceID)
	require.NotEmpty(t, state.Scope.ACLHeadID)
	return state.Scope.ACLHeadID
}

func managedLiveACLWaitFrontier(t *testing.T, ctx context.Context, owner *sdk.SDK, adminSpace space.Space, treeID, spaceID, networkID string,
	root *consensusproto.RawRecordWithId, expectedHead string, admin, subject *accountdata.AccountKeys, allowed bool) {
	t.Helper()
	networkKey, err := crypto.DecodeNetworkId(networkID)
	managedLiveACLNoError(t, err, "original-network-acceptor-key")
	managedLiveACLAwait(t, ctx, "same-serving-tree-signed-acl-frontier", func(attempt context.Context) bool {
		_ = adminSpace.SyncHeads(attempt)
		p, err := owner.PoolInternal().Get(attempt, treeID)
		if err != nil {
			return false
		}
		request, err := syncacl.NewRequest(treeID, root.Id, spaceID, root.Id, root).Proto()
		if err != nil {
			return false
		}
		var observed aclresponse.Response
		messages := 0
		err = p.DoDrpc(attempt, func(conn drpc.Conn) error {
			stream, callErr := spacesyncproto.NewDRPCSpaceSyncClient(conn).ObjectSyncRequestStream(attempt, request.(*spacesyncproto.ObjectSyncMessage))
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
				messages++
				if messages != 1 || len(message.Payload) > 1<<20 {
					return errors.New("ACL stream exceeded one bounded native snapshot")
				}
				if parseErr := observed.SetProtoMessage(message); parseErr != nil {
					return parseErr
				}
			}
		})
		if err != nil || messages != 1 || observed.SpaceId != spaceID || observed.ObjectId != root.Id ||
			observed.Root == nil || observed.Root.Id != root.Id || !bytes.Equal(observed.Root.Payload, root.Payload) ||
			observed.Head == "" || (expectedHead != "" && observed.Head != expectedHead) {
			return false
		}
		if len(observed.Records) > 128 {
			return false
		}
		// Original RecordsAfter/Storage.GetAfterOrder can include the root.
		// Accept only that exact first copy; never synthesize/reorder a record.
		tail := observed.Records
		if len(tail) != 0 && tail[0] != nil && tail[0].Id == root.Id {
			if !bytes.Equal(tail[0].Payload, root.Payload) {
				return false
			}
			tail = tail[1:]
		}
		records := append([]*consensusproto.RawRecordWithId{root}, tail...)
		seen := map[string]bool{}
		for _, record := range records {
			if record == nil || record.Id == "" || len(record.Payload) == 0 || seen[record.Id] {
				return false
			}
			seen[record.Id] = true
		}
		// Validate both original domains on the same untouched native records:
		// full author/permission transitions, and the actual network acceptor.
		// These temporary read views never enter a running SDK or grant authority.
		for _, verifier := range []recordverifier.AcceptorVerifier{
			recordverifier.NewValidateFull(), recordverifier.New(networkKey),
		} {
			storage, storageErr := list.NewInMemoryStorage(root.Id, records)
			if storageErr != nil {
				return false
			}
			verified, verifyErr := list.BuildAclListWithIdentity(admin, storage, verifier)
			if verifyErr != nil {
				return false
			}
			valid := func() bool {
				defer verified.Close(attempt)
				verified.RLock()
				defer verified.RUnlock()
				return verified.Head().Id == observed.Head &&
					!verified.AclState().Permissions(admin.SignKey.GetPublic()).NoPermissions() &&
					(!verified.AclState().Permissions(subject.SignKey.GetPublic()).NoPermissions()) == allowed
			}()
			if !valid {
				return false
			}
		}
		return true
	})
}

func managedLiveACLReadTree(ctx context.Context, p peer.Peer, spaceID, objectID string) (managedLiveACLRawWitness, error) {
	out := managedLiveACLRawWitness{PeerID: p.Id(), ObjectID: objectID}
	attempt, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	request, err := synctree.NewRequest(p.Id(), spaceID, objectID, nil, nil, nil).Proto()
	if err != nil {
		return out, err
	}
	records := map[string]string{}
	err = p.DoDrpc(attempt, func(conn drpc.Conn) error {
		stream, callErr := spacesyncproto.NewDRPCSpaceSyncClient(conn).ObjectSyncRequestStream(attempt, request.(*spacesyncproto.ObjectSyncMessage))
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
				return errors.New("bounded native raw observation exceeded")
			}
			var response treeresponse.Response
			if parseErr := response.SetProtoMessage(message); parseErr != nil {
				return parseErr
			}
			if response.SpaceId != spaceID || response.ObjectId != objectID || response.Root == nil || response.Root.Id != objectID || len(response.Root.RawChange) == 0 {
				return errors.New("native raw response scope/root differs")
			}
			rootHash := managedLiveACLHash(response.Root.RawChange)
			if out.RootSHA256 != "" && out.RootSHA256 != rootHash {
				return errors.New("native response root changed within stream")
			}
			out.RootSHA256 = rootHash
			heads := append([]string(nil), response.Heads...)
			sort.Strings(heads)
			// The original iterator reports progressive heads per batch. Its
			// final complete batch, followed by EOF, owns the delivered frontier.
			out.Heads = heads
			for _, change := range response.Changes {
				if change == nil || change.Id == "" || len(change.RawChange) == 0 {
					return errors.New("invalid native raw record")
				}
				if _, exists := records[change.Id]; exists {
					return errors.New("duplicate raw record")
				}
				records[change.Id] = managedLiveACLHash(change.RawChange)
			}
		}
	})
	if err != nil {
		return out, err
	}
	if out.MessageCount == 0 || len(records) == 0 || len(out.Heads) == 0 {
		return out, errors.New("empty native raw transfer")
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
	return out, nil
}

func managedLiveACLAwaitTree(t *testing.T, ctx context.Context, owner *sdk.SDK, sp space.Space, treeID, spaceID, objectID string, required []string) managedLiveACLRawWitness {
	t.Helper()
	var out managedLiveACLRawWitness
	managedLiveACLAwait(t, ctx, "actual-responsible-tree-native-content", func(attempt context.Context) bool {
		_ = sp.SyncHeads(attempt)
		p, err := owner.PoolInternal().Get(attempt, treeID)
		if err != nil {
			return false
		}
		policy, valid := secureservice.CtxManagedReadPolicy(p.Context())
		if !valid || policy != secureservice.ManagedReadPolicyV1 {
			return false
		}
		out, err = managedLiveACLReadTree(attempt, p, spaceID, objectID)
		if err != nil {
			return false
		}
		for _, want := range required {
			i := sort.SearchStrings(out.RecordIDs, want)
			if i == len(out.RecordIDs) || out.RecordIDs[i] != want {
				return false
			}
		}
		return true
	})
	return out
}

func managedLiveACLAssertDenied(t *testing.T, ctx context.Context, p peer.Peer, spaceID, objectID string) {
	t.Helper()
	witness, err := managedLiveACLReadTree(ctx, p, spaceID, objectID)
	require.Zero(t, witness.MessageCount, "even a managed root must not be delivered")
	require.Zero(t, witness.PayloadBytes)
	require.Error(t, err)
	// managedread.ErrDenied is deliberately not a new production RPC code.
	// Original DRPC preserves its code-zero message. Timeouts, EOF/not-found,
	// policy/transport errors or connection closure do NOT count as ACL denial.
	require.Zero(t, rpcerr.Code(err))
	require.Equal(t, managedread.ErrDenied.Error(), err.Error())
	managedLiveACLCheckPeer(t, p, p.Id(), true)
}

func managedLiveACLWaitSource(t *testing.T, ctx context.Context, sp space.Space, input space.ManagedSourceInput, original space.ManagedSourceResult, currentText string) {
	t.Helper()
	managedLiveACLAwait(t, ctx, "original-signed-source-receipt-and-current-projection", func(attempt context.Context) bool {
		_ = sp.SyncHeads(attempt)
		recovered, err := space.RecoverManagedSource(attempt, sp, input)
		if err != nil || recovered.Identity != original.Identity || recovered.Reference != original.Reference ||
			recovered.ChangeID != original.ChangeID || recovered.Fingerprint != original.Fingerprint ||
			recovered.OperationID != input.OperationID || recovered.PayloadHash != input.PayloadHash ||
			recovered.SourceHash != input.SourceHash || recovered.Acknowledgement != "signedLocalCommit" || !recovered.Replayed {
			return false
		}
		if recovered.CurrentReference == nil || recovered.CurrentState != "ready" {
			return false
		}
		doc, _, err := markdown.GetWithSequence(attempt, sp, original.Reference.ObjectID, "editor_blocks")
		return err == nil && strings.TrimSpace(doc.Content) == currentText
	})
}
