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

func TestPreparedPartCrashChild(t *testing.T) {
	dir := os.Getenv("PINKHA_PREPARED_PART_CHILD")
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
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "atomic part crash"})
	require.NoError(t, err)
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "part owner"})
	require.NoError(t, err)
	spec := nativeMigrationPart(owner)
	in := definitionInput(t, sp, "part/crash", spec)
	p, err := sp.Objects().(space.PreparedDefinitionService).PrepareMigrationDefinition(ctx, in, spec)
	require.NoError(t, err)
	require.Len(t, p.RecordIDs, 6)
	saved := definitionCrashReceipt{SpaceID: sp.Id(), Inputs: []space.MigrationInput{in}, Prepared: []space.MigrationReceipt{p}}
	raw, err = json.Marshal(saved)
	require.NoError(t, err)
	f, err := os.OpenFile(filepath.Join(dir, "prepared.json"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	require.NoError(t, err)
	_, err = f.Write(raw)
	require.NoError(t, err)
	require.NoError(t, f.Sync())
	require.NoError(t, f.Close())
	select {}
}
func TestPreparedPartActualProcessCrashKeepsEntireAtomicBatch(t *testing.T) {
	dir := t.TempDir()
	seeds := newSeeds(t)
	setup := fullFileCrashSetup{filepath.Join(dir, "sdk"), localNetwork(t), seeds.account, seeds.device}
	raw, err := json.Marshal(setup)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "setup.json"), raw, 0600))
	exe, err := os.Executable()
	require.NoError(t, err)
	cmd := exec.Command(exe, "-test.run=^TestPreparedPartCrashChild$", "-test.count=1", "-test.timeout=120s")
	cmd.Env = append(os.Environ(), "PINKHA_PREPARED_PART_CHILD="+dir)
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
	require.Len(t, saved.Prepared, 1)
	p := saved.Prepared[0]
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(setup.Directory, setup.Network), seeds)
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Get(ctx, saved.SpaceID)
	require.NoError(t, err)
	native := sp.Objects().(space.PreparedDefinitionService)
	status, err := native.MigrationDefinitionStatus(ctx, saved.Inputs[0].IntentID)
	require.NoError(t, err)
	require.Equal(t, p, status)
	parts, err := sp.Types().Parts(ctx, p.ObjectID)
	require.NoError(t, err)
	require.Empty(t, parts)
	done := finishDefinition(t, ctx, native, saved.Inputs[0], p)
	require.Equal(t, p.ChangeID, done.ChangeID)
	require.Equal(t, p.RecordIDs, done.RecordIDs)
	parts, err = sp.Types().Parts(ctx, p.ObjectID)
	require.NoError(t, err)
	require.Len(t, parts, 1)
	require.Len(t, parts[0].Datasets, 2)
	require.Equal(t, p.RecordIDs[0], parts[0].Id)
	again := finishDefinition(t, ctx, native, saved.Inputs[0], p)
	require.Equal(t, done, again)
	t.Log("part_crash actual_process_killed=true graceful_close=false original_atomic_six_record_ids=true half_applied_rows=0 duplicate_parts=0")
}
