package migrationnative

import (
	"context"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

type definitionCrashReceipt struct {
	SpaceID  string
	Inputs   []space.MigrationInput
	Prepared []space.MigrationReceipt
}

func TestPreparedDefinitionsCrashChild(t *testing.T) {
	dir := os.Getenv("PINKHA_PREPARED_DEFINITION_CHILD")
	if dir == "" {
		t.Skip("private child process only")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "setup.json"))
	require.NoError(t, err)
	var setup fullFileCrashSetup
	require.NoError(t, json.Unmarshal(raw, &setup))
	ctx := context.Background()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(setup.Directory, setup.Network), &seedProvider{setup.Account, setup.Device})
	require.NoError(t, err)
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "definition crash"})
	require.NoError(t, err)
	native := sp.Objects().(space.PreparedDefinitionService)
	// A complete owner allows an independent property reservation, while a
	// second type remains at its signed-but-unapplied bootstrap boundary.
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "existing owner"})
	require.NoError(t, err)
	specs := []space.MigrationDefinitionSpec{
		{Kind: space.MigrationTypeDefinition, Type: &space.TypeCreateParams{Name: "crash type", XKey: "crash-type"}},
		{Kind: space.MigrationPropertyDefinition, OwnerObjectID: owner, Property: &space.PropertyDraft{Name: "crash property", Kind: space.PropertyKindString}},
	}
	saved := definitionCrashReceipt{SpaceID: sp.Id()}
	for i, spec := range specs {
		in := definitionInput(t, sp, "crash/"+spec.Kind, spec)
		p, err := native.PrepareMigrationDefinition(ctx, in, spec)
		require.NoError(t, err)
		if i == 0 {
			for range 2 {
				p, err = native.CommitMigrationDefinition(ctx, commitOf(in, p))
				require.NoError(t, err)
			}
			require.Equal(t, "definition-bootstrap-prepared", p.Stage)
		}
		saved.Inputs = append(saved.Inputs, in)
		saved.Prepared = append(saved.Prepared, p)
	}
	raw, err = json.Marshal(saved)
	require.NoError(t, err)
	f, err := os.OpenFile(filepath.Join(dir, "prepared.json"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	require.NoError(t, err)
	_, err = f.Write(raw)
	require.NoError(t, err)
	require.NoError(t, f.Sync())
	require.NoError(t, f.Close())
	select {} // Parent kills without SDK.Close or normal database teardown.
}
func TestPreparedDefinitionsActualProcessCrashKeepsSignedIdentities(t *testing.T) {
	dir := t.TempDir()
	seeds := newSeeds(t)
	setup := fullFileCrashSetup{filepath.Join(dir, "sdk"), localNetwork(t), seeds.account, seeds.device}
	raw, err := json.Marshal(setup)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "setup.json"), raw, 0600))
	exe, err := os.Executable()
	require.NoError(t, err)
	cmd := exec.Command(exe, "-test.run=^TestPreparedDefinitionsCrashChild$", "-test.count=1", "-test.timeout=120s")
	cmd.Env = append(os.Environ(), "PINKHA_PREPARED_DEFINITION_CHILD="+dir)
	log, err := os.OpenFile(filepath.Join(dir, "child.log"), os.O_CREATE|os.O_WRONLY, 0600)
	require.NoError(t, err)
	defer log.Close()
	cmd.Stdout, cmd.Stderr = log, log
	require.NoError(t, cmd.Start())
	defer func() {
		if cmd.Process != nil {
			_ = cmd.Process.Kill()
		}
	}()
	require.Eventually(t, func() bool {
		raw, e := os.ReadFile(filepath.Join(dir, "prepared.json"))
		return e == nil && json.Valid(raw)
	}, 60*time.Second, 50*time.Millisecond)
	require.NoError(t, cmd.Process.Kill())
	require.Error(t, cmd.Wait())
	require.False(t, cmd.ProcessState.Success())
	raw, err = os.ReadFile(filepath.Join(dir, "prepared.json"))
	require.NoError(t, err)
	var saved definitionCrashReceipt
	require.NoError(t, json.Unmarshal(raw, &saved))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(setup.Directory, setup.Network), seeds)
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Get(ctx, saved.SpaceID)
	require.NoError(t, err)
	native := sp.Objects().(space.PreparedDefinitionService)
	for i, p := range saved.Prepared {
		status, err := native.MigrationDefinitionStatus(ctx, saved.Inputs[i].IntentID)
		require.NoError(t, err)
		require.Equal(t, p, status)
		done := finishDefinition(t, ctx, native, saved.Inputs[i], p)
		require.Equal(t, p.ChangeID, done.ChangeID)
		require.Equal(t, p.RecordIDs, done.RecordIDs)
	}
	row, err := sp.Objects().Get(ctx, saved.Prepared[0].ObjectID)
	require.NoError(t, err)
	require.Equal(t, "crash type", row.GetString("any", "name"))
	props, err := sp.Types().Properties(ctx, saved.Prepared[1].ObjectID)
	require.NoError(t, err)
	found := 0
	for _, p := range props {
		if p.Id == saved.Prepared[1].RecordIDs[0] {
			found++
			require.Equal(t, "crash property", p.Name)
		}
	}
	require.Equal(t, 1, found)
	t.Log("definition_crash actual_process_killed=true graceful_close=false original_signed_type_bootstrap_and_property_recovered=true duplicate_rows=0")
}
