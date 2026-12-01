package migrationnative

import (
	"context"
	"fmt"
	"strings"
	"sync"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func propertyUpdateInput(t *testing.T, sp space.Space, key string, spec space.MigrationPropertyUpdateSpec) space.MigrationInput {
	t.Helper()
	cap, err := sp.Objects().(space.PreparedMigrationService).MigrationCapabilities(context.Background())
	require.NoError(t, err)
	in := nativeInput(t, cap, key, spec)
	in.Contract = space.PreparedPropertyUpdateContract
	return in
}
func propertyUpdateReadSeq(t *testing.T, ctx context.Context, sp space.Space, id string) uint64 {
	t.Helper()
	row, err := sp.Properties().Get(ctx, id)
	require.NoError(t, err)
	require.NotNil(t, row)
	seq := row.GetInt("_applySeq")
	require.Positive(t, seq)
	return uint64(seq)
}

func TestPreparedPropertyUpdateNativeCyclesRestartAndUnrelatedFields(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	cfg, seeds := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	var sdk *anysyncsdk.SDK
	var sp space.Space
	var native space.PreparedPropertyUpdateService
	var sid string
	open := func() {
		var err error
		sdk, err = anysyncsdk.Open(ctx, cfg, seeds)
		require.NoError(t, err)
		if sid == "" {
			sp, err = sdk.Spaces().Create(ctx, space.CreateRequest{Name: "cyclic relation migration"})
			if err == nil {
				sid = sp.Id()
			}
		} else {
			sp, err = sdk.Spaces().Get(ctx, sid)
		}
		require.NoError(t, err)
		native = sp.Objects().(space.PreparedPropertyUpdateService)
	}
	closeSDK := func() { require.NoError(t, sdk.Close()); sdk = nil }
	t.Cleanup(func() {
		if sdk != nil {
			_ = sdk.Close()
		}
	})
	open()
	caps, err := native.MigrationPropertyUpdateCapabilities(ctx)
	require.NoError(t, err)
	require.Equal(t, space.PreparedPropertyUpdateContract, caps.Contract)
	require.Equal(t, 128, caps.MaxPatchKeys)
	require.False(t, caps.NetworkVerified)
	typeID, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "Cyclic documents"})
	require.NoError(t, err)
	relation, err := sp.Types().AddProperty(ctx, typeID, space.PropertyDraft{Name: "Related", Kind: space.PropertyKindArray, XFormat: map[string]any{"type": "relation", "config": map[string]any{"multiple": true}}})
	require.NoError(t, err)
	ids := make([]string, 2)
	// All target native IDs exist before any cycle is finalized.
	for i := range ids {
		r, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: typeID, InitialProperties: map[string]map[string]any{"any": {"name": fmt.Sprintf("source-%d", i)}}})
		require.NoError(t, err)
		ids[i] = r.ObjectID
	}
	specs := make([]space.MigrationPropertyUpdateSpec, 2)
	inputs := make([]space.MigrationInput, 2)
	prepared := make([]space.MigrationReceipt, 2)
	for i := range ids {
		specs[i] = space.MigrationPropertyUpdateSpec{ObjectID: ids[i], OwnerID: typeID, Patch: map[string]any{relation: []any{"any://" + ids[1-i]}}, ExpectedApplySeq: propertyUpdateReadSeq(t, ctx, sp, ids[i])}
		inputs[i] = propertyUpdateInput(t, sp, fmt.Sprintf("cycles/%d", i), specs[i])
		prepared[i], err = native.PrepareMigrationPropertyUpdate(ctx, inputs[i], specs[i], nil)
		require.NoError(t, err)
		require.Equal(t, "properties-prepared", prepared[i].Stage)
		require.Equal(t, []string{ids[i]}, prepared[i].RecordIDs)
		row, err := sp.Properties().Get(ctx, ids[i])
		require.NoError(t, err)
		require.Nil(t, row.Get(typeID, relation), "prepare must not write a relation")
	}
	closeSDK()
	open()
	for i := range ids {
		r, err := native.PrepareMigrationPropertyUpdate(ctx, inputs[i], specs[i], nil)
		require.NoError(t, err)
		require.Equal(t, prepared[i], r)
		var wg sync.WaitGroup
		results := make(chan space.MigrationReceipt, 4)
		errs := make(chan error, 4)
		for range 4 {
			wg.Add(1)
			go func() {
				defer wg.Done()
				r, e := native.CommitMigrationPropertyUpdate(ctx, commitOf(inputs[i], prepared[i]), nil)
				results <- r
				errs <- e
			}()
		}
		wg.Wait()
		close(results)
		close(errs)
		for e := range errs {
			require.NoError(t, e)
		}
		for r := range results {
			require.Equal(t, "complete", r.Stage)
			require.Equal(t, "committed", r.Outcome)
			require.Equal(t, prepared[i].ChangeID, r.ChangeID)
			require.Equal(t, prepared[i].RecordIDs, r.RecordIDs)
		}
	}
	// A second independently bound owner/key update must not invalidate the
	// original relation just because the object's whole-row sequence advanced.
	name := space.MigrationPropertyUpdateSpec{ObjectID: ids[0], OwnerID: "any", Patch: map[string]any{"name": "כותרת חדשה é 😀"}, ExpectedApplySeq: propertyUpdateReadSeq(t, ctx, sp, ids[0])}
	ni := propertyUpdateInput(t, sp, "cycles/name", name)
	np, err := native.PrepareMigrationPropertyUpdate(ctx, ni, name, nil)
	require.NoError(t, err)
	nr, err := native.CommitMigrationPropertyUpdate(ctx, commitOf(ni, np), nil)
	require.NoError(t, err)
	require.Equal(t, "committed", nr.Outcome)
	closeSDK()
	open()
	for i, id := range ids {
		r, err := native.MigrationPropertyUpdateStatus(ctx, inputs[i].IntentID, nil)
		require.NoError(t, err)
		require.Equal(t, "committed", r.Outcome)
		require.Equal(t, prepared[i].ChangeID, r.ChangeID)
		row, err := sp.Properties().Get(ctx, id)
		require.NoError(t, err)
		refs := row.GetArray(typeID, relation)
		require.Len(t, refs, 1)
		require.Equal(t, "any://"+ids[1-i], refs[0].GetString())
		again, err := native.CommitMigrationPropertyUpdate(ctx, commitOf(inputs[i], prepared[i]), nil)
		require.NoError(t, err)
		require.Equal(t, r, again)
	}
	row, err := sp.Properties().Get(ctx, ids[0])
	require.NoError(t, err)
	require.Equal(t, "כותרת חדשה é 😀", row.GetString("any", "name"))
	t.Log("property_update native_cycle=true immutable_ids=true sdk_reopens=2 concurrent_commit_callers=4 unrelated_owner_write_preserved=true network_verified=false")
}

func TestPreparedPropertyUpdateNativeScopeRevisionAndImmutableIntentRefusals(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t))
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "strict property updates"})
	require.NoError(t, err)
	n := sp.Objects().(space.PreparedPropertyUpdateService)
	typ, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "scope"})
	require.NoError(t, err)
	local, err := sp.Types().AddProperty(ctx, typ, space.PropertyDraft{Name: "local", Kind: space.PropertyKindString, Scope: space.ScopeLocal})
	require.NoError(t, err)
	account, err := sp.Types().AddProperty(ctx, typ, space.PropertyDraft{Name: "account", Kind: space.PropertyKindString, Scope: space.ScopeAccount})
	require.NoError(t, err)
	obj, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: typ})
	require.NoError(t, err)
	base := space.MigrationPropertyUpdateSpec{ObjectID: obj.ObjectID, OwnerID: "any", Patch: map[string]any{"name": "reserved"}, ExpectedApplySeq: propertyUpdateReadSeq(t, ctx, sp, obj.ObjectID)}
	cases := []space.MigrationPropertyUpdateSpec{base, base, base, base, base, base, base, base}
	cases[0].ExpectedApplySeq++
	cases[1].Patch = map[string]any{"type": "page"}
	cases[2].Patch = map[string]any{"collections": []any{}}
	cases[3].Patch = map[string]any{"name": nil}
	cases[4].Patch = map[string]any{}
	cases[5].OwnerID = typ
	cases[5].Patch = map[string]any{local: "no local write"}
	cases[6].OwnerID = typ
	cases[6].Patch = map[string]any{account: "no account write"}
	cases[7].OwnerID = typ
	cases[7].Patch = map[string]any{"undeclared": "refuse"}
	for i, spec := range cases {
		in := propertyUpdateInput(t, sp, fmt.Sprintf("refusal/%d", i), spec)
		_, err = n.PrepareMigrationPropertyUpdate(ctx, in, spec, nil)
		require.Error(t, err)
		_, err = n.MigrationPropertyUpdateStatus(ctx, in.IntentID, nil)
		require.ErrorIs(t, err, space.ErrMigrationNotFound)
	}
	in := propertyUpdateInput(t, sp, "refusal/prepared", base)
	p, err := n.PrepareMigrationPropertyUpdate(ctx, in, base, nil)
	require.NoError(t, err)
	changed := base
	changed.Patch = map[string]any{"name": "replacement"}
	_, err = n.PrepareMigrationPropertyUpdate(ctx, in, changed, nil)
	require.ErrorIs(t, err, space.ErrMigrationCollision)
	wrong := in
	wrong.StoreID = strings.Repeat("0", 64)
	_, err = n.PrepareMigrationPropertyUpdate(ctx, wrong, base, nil)
	require.Error(t, err)
	duplicate := in
	duplicate.IntentID = strings.Repeat("f", 64)
	_, err = n.PrepareMigrationPropertyUpdate(ctx, duplicate, base, nil)
	require.ErrorIs(t, err, space.ErrMigrationCollision)
	_, err = space.SetConditionalValidated(ctx, sp, obj.ObjectID, "any", map[string]any{"description": "concurrent unrelated writer"}, base.ExpectedApplySeq, nil)
	require.NoError(t, err)
	stale, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(in, p), nil)
	require.NoError(t, err)
	require.Equal(t, "obsolete", stale.Outcome)
	require.Equal(t, p.ChangeID, stale.ChangeID)
	row, err := sp.Properties().Get(ctx, obj.ObjectID)
	require.NoError(t, err)
	require.NotEqual(t, "reserved", row.GetString("any", "name"))
	again, err := n.PrepareMigrationPropertyUpdate(ctx, in, base, nil)
	require.NoError(t, err)
	require.Equal(t, stale, again)
	t.Log("property_update refusal stale_revision=true changed_heads=true local_scope=true account_scope=true membership_mutation=true immutable_collision=true")
}

func TestPreparedPropertyUpdateNativeModifiedAndDeletedAreTerminal(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	cfg, seeds := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	sdk, err := anysyncsdk.Open(ctx, cfg, seeds)
	require.NoError(t, err)
	t.Cleanup(func() {
		if sdk != nil {
			_ = sdk.Close()
		}
	})
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "terminal property update"})
	require.NoError(t, err)
	sid := sp.Id()
	n := sp.Objects().(space.PreparedPropertyUpdateService)
	obj, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	spec := space.MigrationPropertyUpdateSpec{ObjectID: obj.ObjectID, OwnerID: "any", Patch: map[string]any{"name": "original migration"}, ExpectedApplySeq: propertyUpdateReadSeq(t, ctx, sp, obj.ObjectID)}
	in := propertyUpdateInput(t, sp, "terminal/name", spec)
	p, err := n.PrepareMigrationPropertyUpdate(ctx, in, spec, nil)
	require.NoError(t, err)
	done, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(in, p), nil)
	require.NoError(t, err)
	require.Equal(t, "committed", done.Outcome)
	_, err = space.SetConditionalValidated(ctx, sp, obj.ObjectID, "any", map[string]any{"name": "subsequent edit"}, propertyUpdateReadSeq(t, ctx, sp, obj.ObjectID), nil)
	require.NoError(t, err)
	modified, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(in, p), nil)
	require.NoError(t, err)
	require.Equal(t, "committed_modified", modified.Outcome)
	require.Equal(t, p.ChangeID, modified.ChangeID)
	_, err = space.SetConditionalValidated(ctx, sp, obj.ObjectID, "any", map[string]any{"name": "original migration"}, propertyUpdateReadSeq(t, ctx, sp, obj.ObjectID), nil)
	require.NoError(t, err)
	require.NoError(t, sdk.Close())
	sdk = nil
	sdk, err = anysyncsdk.Open(ctx, cfg, seeds)
	require.NoError(t, err)
	sp, err = sdk.Spaces().Get(ctx, sid)
	require.NoError(t, err)
	n = sp.Objects().(space.PreparedPropertyUpdateService)
	reopened, err := n.PrepareMigrationPropertyUpdate(ctx, in, spec, nil)
	require.NoError(t, err)
	require.Equal(t, modified, reopened, "same value restored by a later edit cannot revive this intent")
	other, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	spec.ObjectID = other.ObjectID
	spec.ExpectedApplySeq = propertyUpdateReadSeq(t, ctx, sp, other.ObjectID)
	di := propertyUpdateInput(t, sp, "terminal/deleted", spec)
	dp, err := n.PrepareMigrationPropertyUpdate(ctx, di, spec, nil)
	require.NoError(t, err)
	_, err = n.CommitMigrationPropertyUpdate(ctx, commitOf(di, dp), nil)
	require.NoError(t, err)
	require.NoError(t, sp.Objects().Delete(ctx, other.ObjectID))
	deleted, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(di, dp), nil)
	require.NoError(t, err)
	require.Equal(t, "obsolete", deleted.Outcome)
	require.Equal(t, dp.ObjectID, deleted.ObjectID)
	require.Equal(t, dp.ChangeID, deleted.ChangeID)
	_, err = sp.Objects().Get(ctx, other.ObjectID)
	require.Error(t, err)
	t.Log("property_update modified_terminal_after_reopen=true deleted_not_recreated=true original_change_preserved=true")
}
