package server

import (
	"context"
	"encoding/json"
	"net/http"
	"path/filepath"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/app/logger"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/labstack/echo/v4"
	"github.com/stretchr/testify/require"
)

// Orderly real-store reopen, explicitly distinct from the separately qualified
// SIGKILL recovery controls. The router/SDK/wallet are rebuilt from owned disk.
func preparedCollectionReopen(t *testing.T, old *deps, spaceID string) (*echo.Echo, space.Space) {
	t.Helper()
	root, cfg, account, networkID := old.root, old.cfg, old.account, old.networkId
	old.teardownEngine(logger.NewNamed("prepared-collection-reopen"), api.SubscribeClosedServerShutdown)
	provider, created, err := OpenWallet(filepath.Join(root, "wallet.key"), "", "", 0)
	require.NoError(t, err)
	require.False(t, created)
	nodeconf, err := config.LoadNodeconf(cfg.Network)
	require.NoError(t, err)
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	sdk, err := OpenSDK(ctx, cfg, nodeconf, root, provider)
	require.NoError(t, err)
	currentAccount, err := AccountID(ctx, provider)
	require.NoError(t, err)
	require.Equal(t, account, currentAccount)
	eng := newEngine()
	eng.sdk, eng.account = sdk, account
	eng.signKey, err = accountKey(ctx, provider)
	require.NoError(t, err)
	eng.chunkers = NewIndexRegistry()
	eng.derived, err = resolveDerivedSpaces(ctx, sdk)
	require.NoError(t, err)
	d := &deps{startedAt: time.Now().UTC(), networkId: networkID, shutdown: make(chan struct{}, 1),
		root: root, cfg: cfg, runCtx: context.Background(), eng: eng, sdk: sdk,
		account: account, signKey: eng.signKey, derived: eng.derived, shutdownCtx: eng.ctx}
	d.ready.Store(true)
	t.Cleanup(func() {
		d.teardownEngine(logger.NewNamed("prepared-collection-cleanup"), api.SubscribeClosedServerShutdown)
	})
	sp, err := sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	return buildEcho(d), sp
}

func preparedCollectionCommit(t *testing.T, router http.Handler, path string, original space.MigrationReceipt) space.MigrationReceipt {
	t.Helper()
	raw, err := json.Marshal(space.MigrationCommit{Contract: original.Contract, StoreID: original.StoreID,
		PlanID: original.PlanID, PlanSHA256: original.PlanSHA256, Fingerprint: original.Fingerprint})
	require.NoError(t, err)
	response := doJSON(t, router, http.MethodPost, path+"/commit", string(raw))
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var result space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &result))
	require.Equal(t, original.IntentID, result.IntentID)
	require.Equal(t, original.Fingerprint, result.Fingerprint)
	require.Equal(t, original.ObjectID, result.ObjectID)
	return result
}

func TestPreparedCollectionPropertyHTTPNativeOwnerReopenAndCollision(t *testing.T) {
	d, router, sp, ordinaryObject, cap := inlineHTTPFixture(t)
	cap.Contract = space.PreparedDefinitionContract
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration/intents/"
	rootRaw := []byte(`{"kind":"collectionDefinition","collection":{"name":"אוסף מקורי","xKey":"prepared-owner-collection"}}`)
	rootID, rootBody := inlineHTTPRequest(t, cap, "collection-owner/root", rootRaw)
	rootPath := base + rootID + "/definition"
	response := doJSON(t, router, http.MethodPut, rootPath+"/prepare", rootBody)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var root space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &root))
	for range 3 {
		root = preparedCollectionCommit(t, router, rootPath, root)
	}
	require.Equal(t, "committed", root.Outcome)
	property := api.MigrationDefinitionSpec{Kind: space.MigrationPropertyDefinition, OwnerObjectID: root.ObjectID,
		Property: &api.AddPropertyRequest{Name: "מאפיין אוסף", Kind: "string", XKey: "original-field"}}
	propertyRaw, err := json.Marshal(property)
	require.NoError(t, err)
	id, body := inlineHTTPRequest(t, cap, "collection-owner/property", propertyRaw)
	path := base + id + "/definition"
	response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var prepared space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &prepared))
	require.Equal(t, "definition-property-prepared", prepared.Stage)
	require.Len(t, prepared.RecordIDs, 1)
	complete := preparedCollectionCommit(t, router, path, prepared)
	require.Equal(t, "committed", complete.Outcome)
	require.Equal(t, prepared.RecordIDs, complete.RecordIDs)
	require.Equal(t, prepared.ChangeID, complete.ChangeID)

	router, sp = preparedCollectionReopen(t, d, sp.Id())
	// A known intent must bypass handle preflight and reconcile its original
	// property, even though its own XKey now exists in the collection.
	response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var recovered space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
	require.Equal(t, complete, recovered)
	defs, err := sp.Collections().Properties(context.Background(), root.ObjectID)
	require.NoError(t, err)
	require.Len(t, defs, 1)
	require.Equal(t, complete.RecordIDs[0], defs[0].Id)
	require.Equal(t, "original-field", defs[0].XKey)
	response = doJSON(t, router, http.MethodGet, "/v1/spaces/"+sp.Id()+"/collections/"+root.ObjectID+"/properties", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	require.Contains(t, response.Body.String(), complete.RecordIDs[0])

	collisionID, collisionBody := inlineHTTPRequest(t, cap, "collection-owner/duplicate-xkey", propertyRaw)
	response = doJSON(t, router, http.MethodPut, base+collisionID+"/definition/prepare", collisionBody)
	require.Equal(t, http.StatusConflict, response.Code, response.Body.String())
	require.Contains(t, response.Body.String(), "property.xkey_conflict")
	response = doJSON(t, router, http.MethodGet, base+collisionID+"/definition", "")
	require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())

	property.Property.XKey = "different-field"
	changed, err := json.Marshal(property)
	require.NoError(t, err)
	_, changedBody := inlineHTTPRequest(t, cap, "collection-owner/property", changed)
	response = doJSON(t, router, http.MethodPut, path+"/prepare", changedBody)
	require.Equal(t, http.StatusConflict, response.Code, response.Body.String())
	require.Contains(t, response.Body.String(), "pinkha.migration_collision")

	for source, raw := range map[string][]byte{
		"part-collection": []byte(`{"kind":"partDefinition","ownerObjectId":"` + root.ObjectID + `","part":{"key":"bad","datasets":[{"module":"editor","key":"editor_blocks"}]}}`),
		"ordinary-owner":  []byte(`{"kind":"propertyDefinition","ownerObjectId":"` + ordinaryObject + `","property":{"kind":"string","xKey":"bad"}}`),
	} {
		badID, badBody := inlineHTTPRequest(t, cap, "collection-owner/"+source, raw)
		response = doJSON(t, router, http.MethodPut, base+badID+"/definition/prepare", badBody)
		require.True(t, response.Code == http.StatusBadRequest || response.Code == http.StatusNotFound, response.Body.String())
		response = doJSON(t, router, http.MethodGet, base+badID+"/definition", "")
		require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())
	}
	t.Log("collection_definition_http actual_native_owner=true exact_xkey_and_intent_collision=true ordinary_reopen=true original_property_only=true part_and_ordinary_owner_refused=true")
}

func TestPreparedCollectionPropertyUpdateHTTPNativeDescriptorsMembershipAndReopen(t *testing.T) {
	d, router, sp, _, cap := inlineHTTPFixture(t)
	ctx := context.Background()
	owner, err := sp.Collections().Create(ctx, space.CollectionCreateParams{Name: "Global relation owner", XKey: "global-relations"})
	require.NoError(t, err)
	relation, err := sp.Collections().AddProperty(ctx, owner, space.PropertyDraft{Name: "Related", Kind: space.PropertyKindArray,
		XFormat: map[string]any{"type": "relation", "config": map[string]any{"multiple": true}}})
	require.NoError(t, err)
	member, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page", Collections: []string{owner}})
	require.NoError(t, err)
	other, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	readSeq := func(object string) uint64 {
		row, err := sp.Properties().Get(ctx, object)
		require.NoError(t, err)
		require.Positive(t, row.GetInt("_applySeq"))
		return uint64(row.GetInt("_applySeq"))
	}
	cap.Contract = space.PreparedPropertyUpdateContract
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration/intents/"
	spec := space.MigrationPropertyUpdateSpec{ObjectID: member.ObjectID, OwnerID: owner,
		Patch: map[string]any{relation: []any{"any://" + other.ObjectID}}, ExpectedApplySeq: readSeq(member.ObjectID)}
	for source, bad := range map[string]space.MigrationPropertyUpdateSpec{
		"descriptor": {ObjectID: member.ObjectID, OwnerID: owner, Patch: map[string]any{relation: []any{"any://o/" + sp.Id() + "/" + other.ObjectID}}, ExpectedApplySeq: spec.ExpectedApplySeq},
		"nonmember":  {ObjectID: other.ObjectID, OwnerID: owner, Patch: spec.Patch, ExpectedApplySeq: readSeq(other.ObjectID)},
	} {
		raw, err := json.Marshal(bad)
		require.NoError(t, err)
		id, body := inlineHTTPRequest(t, cap, "collection-update/"+source, raw)
		response := doJSON(t, router, http.MethodPut, base+id+"/property-update/prepare", body)
		require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
		response = doJSON(t, router, http.MethodGet, base+id+"/property-update", "")
		require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())
	}
	raw, err := json.Marshal(spec)
	require.NoError(t, err)
	id, body := inlineHTTPRequest(t, cap, "collection-update/original", raw)
	path := base + id + "/property-update"
	response := doJSON(t, router, http.MethodPut, path+"/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var prepared space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &prepared))
	require.Equal(t, "properties-prepared", prepared.Stage)
	router, sp = preparedCollectionReopen(t, d, sp.Id())
	response = doJSON(t, router, http.MethodGet, path, "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var recovered space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
	require.Equal(t, prepared, recovered)
	complete := preparedCollectionCommit(t, router, path, prepared)
	require.Equal(t, "committed", complete.Outcome)
	require.Equal(t, prepared.ChangeID, complete.ChangeID)
	response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
	require.Equal(t, complete, recovered)
	row, err := sp.Properties().Get(ctx, member.ObjectID)
	require.NoError(t, err)
	values := row.GetArray(owner, relation)
	require.Len(t, values, 1)
	require.Equal(t, "any://"+other.ObjectID, string(values[0].GetStringBytes()))

	// Current collection membership is checked under the native lock. A
	// previously committed intent cannot become a write capability after loss.
	_, err = sp.Properties().DetachCollection(ctx, member.ObjectID, owner)
	require.NoError(t, err)
	row, err = sp.Properties().Get(ctx, member.ObjectID)
	require.NoError(t, err)
	require.Empty(t, row.GetArray("any", "collections"), "the actual native membership was removed")
	response = doJSON(t, router, http.MethodGet, path, "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
	require.Equal(t, "committed_modified", recovered.Outcome)
	require.Equal(t, complete.ChangeID, recovered.ChangeID)
	require.Equal(t, recovered, preparedCollectionCommit(t, router, path, prepared), "known commit must recheck membership without writing")
	_, err = sp.Properties().AttachCollection(ctx, member.ObjectID, owner)
	require.NoError(t, err)
	response = doJSON(t, router, http.MethodGet, path, "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var terminal space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &terminal))
	require.Equal(t, recovered, terminal, "terminal outcomes cannot revive after membership restoration")
	require.Equal(t, terminal, preparedCollectionCommit(t, router, path, prepared), "restoration cannot revive the terminal commit either")
	t.Log("collection_property_update_http real_descriptors=true nonmember_refused_before_reservation=true original_sequence_and_change_survive_reopen=true current_membership_terminal=true")
}
