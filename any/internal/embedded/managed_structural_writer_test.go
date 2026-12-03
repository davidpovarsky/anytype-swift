package embedded

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/server"
)

func TestManagedExperimentalStructuralWriterOptionIsIndependentAndEarly(t *testing.T) {
	base := Options{DataDir: filepath.Join(t.TempDir(), "uncreated"), ListenAddr: loopbackEphemeral,
		NodeconfYAML: nodeconfFixture(t), Mode: config.ModeManaged, ControlToken: "test-owned-control"}
	for _, read := range []string{"", "pinkha-managed-read-acl-v1"} {
		opts := base
		opts.ManagedReadPolicy = read
		if err := validateOptions(opts); err != nil {
			t.Fatal(err)
		}
		cfg := assembleConfig(opts)
		if cfg.ManagedStructuralWriterPolicy != "" || cfg.Network.ManagedReadPolicy != read {
			t.Fatal("read policy implicitly enabled writer admission or was changed")
		}
		opts.ManagedStructuralWriterPolicy = config.ManagedExperimentalStructuralWriterV1
		if err := validateOptions(opts); err != nil {
			t.Fatal(err)
		}
		cfg = assembleConfig(opts)
		if cfg.ManagedStructuralWriterPolicy != opts.ManagedStructuralWriterPolicy || cfg.Network.ManagedReadPolicy != read {
			t.Fatal("the two exact independent selections did not reach original config")
		}
	}

	// A new invalid experiment must refuse before even waiting for the original
	// previous-run drain. This uses the existing private runner seam, not another
	// engine or provider. The barrier is always released on failure/cleanup.
	resetState(t)
	defer resetState(t)
	barrier := make(chan struct{})
	handleMu.Lock()
	previous := stopping
	stopping = barrier
	handleMu.Unlock()
	released := false
	release := func() {
		if !released {
			close(barrier)
			released = true
		}
	}
	defer func() {
		release()
		handleMu.Lock()
		stopping = previous
		handleMu.Unlock()
	}()
	for _, tc := range []struct{ policy, mode, token string }{
		{"unknown-policy", config.ModeManaged, "test-owned-control"},
		{config.ManagedExperimentalStructuralWriterV1, config.ModeStandalone, "test-owned-control"},
		{config.ManagedExperimentalStructuralWriterV1, config.ModeManaged, ""},
	} {
		opts := base
		opts.ManagedStructuralWriterPolicy, opts.Mode, opts.ControlToken = tc.policy, tc.mode, tc.token
		done := make(chan error, 1)
		go func() {
			_, err := startEmbeddedWithRunner(opts, nil, func(context.Context, config.Config, server.RunOptions) error {
				return errors.New("unexpected runner invocation")
			})
			done <- err
		}()
		select {
		case err := <-done:
			if !errors.Is(err, ErrBadOptions) {
				t.Fatalf("invalid experimental selection did not refuse at options: %v", err)
			}
		case <-time.After(time.Second):
			release()
			select {
			case <-done:
			case <-time.After(5 * time.Second):
				t.Fatal("invalid admission failed to drain after test barrier release")
			}
			t.Fatal("invalid experiment waited for the previous-run drain")
		}
		handleMu.Lock()
		reserved := handle != nil
		handleMu.Unlock()
		if reserved {
			t.Fatal("invalid experiment took the original lifecycle reservation")
		}
		if _, err := os.Stat(base.DataDir); !os.IsNotExist(err) {
			t.Fatalf("invalid experiment created a data root: %v", err)
		}
	}
}
