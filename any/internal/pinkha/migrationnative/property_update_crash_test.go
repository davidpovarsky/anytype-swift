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

type propertyUpdateCrashReceipt struct {
	SpaceID  string
	Input    space.MigrationInput
	Spec     space.MigrationPropertyUpdateSpec
	Prepared space.MigrationReceipt
}

func TestPreparedPropertyUpdateCrashChild(t *testing.T) {
	dir := os.Getenv("PINKHA_PREPARED_PROPERTIES_CHILD")
	if dir == "" {
		t.Skip("private crash child only")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "setup.json"))
	require.NoError(t, err)
	var setup fullFileCrashSetup
	require.NoError(t, json.Unmarshal(raw, &setup))
	ctx := context.Background()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(setup.Directory, setup.Network), &seedProvider{setup.Account, setup.Device})
	require.NoError(t, err)
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "property crash"})
	require.NoError(t, err)
	obj, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page", InitialProperties: map[string]map[string]any{"any": {"name": "before"}}})
	require.NoError(t, err)
	spec := space.MigrationPropertyUpdateSpec{ObjectID: obj.ObjectID, OwnerID: "any", Patch: map[string]any{"name": "after crash-bound update"}, ExpectedApplySeq: propertyUpdateReadSeq(t, ctx, sp, obj.ObjectID)}
	in := propertyUpdateInput(t, sp, "crash/property", spec)
	n := sp.Objects().(space.PreparedPropertyUpdateService)
	p, err := n.PrepareMigrationPropertyUpdate(ctx, in, spec, nil)
	require.NoError(t, err)
	if os.Getenv("PINKHA_PREPARED_PROPERTIES_AFTER_COMMIT") == "1" {
		// The parent receives only the original prepared identity. Discard the
		// native commit response to model death before acknowledging it.
		done, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(in, p), nil)
		require.NoError(t, err)
		require.Equal(t, "committed", done.Outcome)
	}
	raw, err = json.Marshal(propertyUpdateCrashReceipt{sp.Id(), in, spec, p})
	require.NoError(t, err)
	f, err := os.OpenFile(filepath.Join(dir, "ready.json"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	require.NoError(t, err)
	_, err = f.Write(raw)
	require.NoError(t, err)
	require.NoError(t, f.Sync())
	require.NoError(t, f.Close())
	select {}
}
func TestPreparedPropertyUpdateActualCrashBeforeAppendAndAfterLostACK(t *testing.T) {
	for _, phase := range []string{"prepared", "commit-ack-lost"} {
		t.Run(phase, func(t *testing.T) {
			dir := t.TempDir()
			seeds := newSeeds(t)
			setup := fullFileCrashSetup{filepath.Join(dir, "sdk"), localNetwork(t), seeds.account, seeds.device}
			raw, err := json.Marshal(setup)
			require.NoError(t, err)
			require.NoError(t, os.WriteFile(filepath.Join(dir, "setup.json"), raw, 0600))
			exe, err := os.Executable()
			require.NoError(t, err)
			cmd := exec.Command(exe, "-test.run=^TestPreparedPropertyUpdateCrashChild$", "-test.count=1", "-test.timeout=120s")
			cmd.Env = append(os.Environ(), "PINKHA_PREPARED_PROPERTIES_CHILD="+dir)
			if phase == "commit-ack-lost" {
				cmd.Env = append(cmd.Env, "PINKHA_PREPARED_PROPERTIES_AFTER_COMMIT=1")
			}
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
			exited := make(chan error, 1)
			go func() { exited <- cmd.Wait() }()
			deadline := time.NewTimer(60 * time.Second)
			defer deadline.Stop()
			tick := time.NewTicker(50 * time.Millisecond)
			defer tick.Stop()
		ready:
			for {
				raw, e := os.ReadFile(filepath.Join(dir, "ready.json"))
				if e == nil && json.Valid(raw) {
					break ready
				}
				select {
				case e := <-exited:
					failure, _ := os.ReadFile(filepath.Join(dir, "child.log"))
					if len(failure) > 8192 {
						failure = failure[len(failure)-8192:]
					}
					t.Fatalf("native child exited before durable receipt: %v\n%s", e, failure)
				case <-deadline.C:
					t.Fatal("native child did not publish its durable receipt")
				case <-tick.C:
				}
			}
			require.NoError(t, cmd.Process.Kill())
			require.Error(t, <-exited)
			require.False(t, cmd.ProcessState.Success())
			raw, err = os.ReadFile(filepath.Join(dir, "ready.json"))
			require.NoError(t, err)
			var saved propertyUpdateCrashReceipt
			require.NoError(t, json.Unmarshal(raw, &saved))
			ctx, cancel := context.WithTimeout(context.Background(), time.Minute)
			defer cancel()
			sdk, err := anysyncsdk.Open(ctx, nativeConfig(setup.Directory, setup.Network), seeds)
			require.NoError(t, err)
			defer sdk.Close()
			sp, err := sdk.Spaces().Get(ctx, saved.SpaceID)
			require.NoError(t, err)
			n := sp.Objects().(space.PreparedPropertyUpdateService)
			status, err := n.MigrationPropertyUpdateStatus(ctx, saved.Input.IntentID, nil)
			require.NoError(t, err)
			require.Equal(t, saved.Prepared.ChangeID, status.ChangeID)
			row, err := sp.Properties().Get(ctx, saved.Spec.ObjectID)
			require.NoError(t, err)
			if phase == "prepared" {
				require.Equal(t, saved.Prepared, status)
				require.Equal(t, "before", row.GetString("any", "name"))
			} else {
				require.Equal(t, "committed", status.Outcome)
				require.Equal(t, "after crash-bound update", row.GetString("any", "name"))
			}
			done, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(saved.Input, saved.Prepared), nil)
			require.NoError(t, err)
			require.Equal(t, "committed", done.Outcome)
			require.Equal(t, saved.Prepared.ChangeID, done.ChangeID)
			seq := propertyUpdateReadSeq(t, ctx, sp, saved.Spec.ObjectID)
			again, err := n.CommitMigrationPropertyUpdate(ctx, commitOf(saved.Input, saved.Prepared), nil)
			require.NoError(t, err)
			require.Equal(t, done, again)
			require.Equal(t, seq, propertyUpdateReadSeq(t, ctx, sp, saved.Spec.ObjectID), "retry must not append or rematerialize another write")
			row, err = sp.Properties().Get(ctx, saved.Spec.ObjectID)
			require.NoError(t, err)
			require.Equal(t, "after crash-bound update", row.GetString("any", "name"))
		})
	}
	if !t.Failed() {
		t.Log("property_update actual_sigkill_processes=2 graceful_close=false before_append_and_after_commit_ack_loss=true original_signed_change_id=true duplicate_append=0")
	}
}
