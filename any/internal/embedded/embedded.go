// Package embedded is the shared, build-tag-free lifecycle core for
// embedding the `any` HTTP server inside a host process. Both mobile
// binding shims sit on top of it: the gomobile `mobile` package
// (`mobile/android`) and the c-archive shim (`mobile/ios`). Each shim is a thin
// host-idiom adapter; this package owns the real logic so it is exercised
// once by a single host-runnable test suite.
//
// What it owns:
//   - a mutex-guarded, single-server-per-process reservation covering
//     pending startup as well as a bound listener;
//   - a drain (`stopping`) channel so a fast restart waits for either
//     stop mode's teardown before re-booting on the same data dir
//     (otherwise a background->foreground restart could run two engines
//     against one data dir);
//   - the GOMEMLIMIT soft cap via debug.SetMemoryLimit (iOS jetsam AND
//     Android's low-memory killer);
//   - config assembly: config.Defaults() + DataDir + Listen.Addr +
//     Network.Nodeconf + index policy (Embedder="none": FTS only) +
//     headless (WebUI.Enabled=false) +
//     the push node peer (Options.PushPeerId/PushAddrs → cfg.Push);
//   - the run via main's canonical embedder seam, server.RunWith.
//
// The embedded path never reads config.yaml or ANY_* env — the host owns
// every input and passes it explicitly through Options. Env in a mobile
// app process is not a configuration channel.
//
// It installs NO os/signal handlers — the caller owns the lifecycle.
package embedded

import (
	"context"
	"errors"
	"fmt"
	"runtime/debug"
	"strings"
	"sync"

	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/server"
	"github.com/anyproto/any/internal/version"
)

// Exported sentinel errors. Code maps them, and every other Start error,
// to the start code both mobile shims return (codes.go).
//
// An empty nodeconfYAML is not an error: it selects the embedded
// production nodeconf, the same default the CLI and desktop sidecar boot
// on. Hosts pass YAML only to override the network.
var (
	// ErrAlreadyRunning: this process already owns a running server or a
	// pending start. The caller must await or Stop that attempt first.
	ErrAlreadyRunning = errors.New("embedded: server already running")
	// ErrBadDataDir: the data directory argument is empty, or could not be
	// resolved / created (bad path, unwritable parent).
	ErrBadDataDir = errors.New("embedded: bad data directory")
	// ErrBadOptions: an Options field the host controls is invalid — an
	// unknown Mode, managed mode without a ControlToken, or a NodeconfYAML
	// that isn't YAML or names no networkId.
	ErrBadOptions = errors.New("embedded: bad options")
)

// BootError wraps a failure after the config validated: engine or
// account boot, listener bind, or a config the runtime rejected. Code
// maps it by its cause, CodeBootFailed when the cause has no code.
type BootError struct{ Err error }

func (e *BootError) Error() string {
	if e.Err == nil {
		return "embedded: server boot failed"
	}
	return "embedded: server boot failed: " + e.Err.Error()
}

func (e *BootError) Unwrap() error { return e.Err }

// gomemlimitBytes is the GOMEMLIMIT soft cap applied at the start of
// Start so Go's GC pacing keeps RSS clear of iOS jetsam and Android's
// low-memory killer.
//
// The cap must sit well above the live heap of a large account, or the
// runtime enters limit-driven collection: a cycle per fraction of a
// megabyte allocated, each marking the whole live heap, at the GC CPU
// limiter's 50% of every core. A 22-space account holds ~250 MB live
// (any-store v2 page buffers alone are ~120 MB), so 256 MiB measured
// 15 GC cycles/s and 4 of 8 cores in mark work for the whole cold sync.
// 2 GiB leaves normal GOGC pacing in charge and still bounds a runaway.
const gomemlimitBytes = 2 << 30 // 2 GiB

// handle is the package-level, mutex-guarded reservation. It is published
// before startup and remains address-less until Ready. Start guards every
// native export against overlap; Stop can also cancel an unpublished start.
var (
	handleMu sync.Mutex
	handle   *serverHandle
	// stopping covers a cancelled running or pending start. Both stop
	// modes publish it before releasing ownership. A cancelled pending
	// start retains any prior drain in its completion chain.
	stopping chan struct{}
)

type serverHandle struct {
	cancel context.CancelFunc // cancels the RunWith ctx
	done   chan struct{}      // closed after prior drain and full attempt completion
	addr   string             // the bound listen address (host:port)
}

// Options are the host-supplied inputs for Start. The embedded path has
// no config file and no env — every knob a host can turn crosses this
// struct explicitly.
type Options struct {
	// DataDir is the server's data root (Context.getFilesDir() on
	// Android, the app container on iOS). Required.
	DataDir string
	// ListenAddr is the loopback listen address; "127.0.0.1:0" lets the
	// OS pick a free port (read it back with Address()).
	ListenAddr string
	// NodeconfYAML is the any-sync network config contents (staging/prod
	// yml). Empty selects the embedded production nodeconf.
	NodeconfYAML string
	// ManagedReadPolicy is an explicit per-run version string. Empty is off.
	// It is independent of Mode and NodeconfYAML and is never inferred from
	// either. The original SDK validates the same exact public contract.
	ManagedReadPolicy string
	// ManagedStructuralWriterPolicy is a separate exact, default-off
	// host selection. It grants no account, ACL or runtime qualification.
	ManagedStructuralWriterPolicy string
	// PushPeerId is the push node's peer id. The push node is a
	// direct out-of-band peer, deliberately NOT part of NodeconfYAML —
	// but it pairs with the nodeconf choice (staging vs prod), so the
	// host supplies both from the same place. With PushAddrs and
	// NodeconfYAML also empty, the production push node applies;
	// otherwise empty = push stays off (409 push.disabled).
	PushPeerId string
	// PushAddrs are the push node's dial addresses, comma-separated —
	// the same format ANY_PUSH_ADDRS parses, e.g.
	// "quic://host:port" or "host:port,host2:port2". A host-named push
	// node needs both PushPeerId and PushAddrs (see PushPeerId).
	PushAddrs string
	// GlobalP2PEnabled overrides the internet-wide p2p layer: an iroh
	// UDP endpoint, a permanent relay session, and a dialable ticket
	// published into the records of every space this account holds.
	// nil takes the same default the CLI gets — on when the host
	// supplied no NodeconfYAML, i.e. the production network. A host
	// that does not want the endpoint sets this to false; there is no
	// config file or env on this path, so this struct is the only way
	// to say so. Publishing a ticket is one-way (docs/30-global-p2p.md
	// § Advertising is a one-way door), so a host that is unsure
	// should decide before the first boot, not after.
	GlobalP2PEnabled *bool

	// Mode is the server ownership mode: "" / "standalone" (the account
	// resolves from the wallet on disk) or "managed" (the host states
	// the account over POST /v1/auth on every boot, keys never touch
	// disk, and logout / switch / shutdown are allowed behind
	// ControlToken). Fixed for the server's lifetime.
	Mode string
	// LocalDiscovery is p2p.localDiscovery: whether mDNS announce and
	// browse start with the engine. nil resolves per platform and mode
	// (config.LocalDiscoveryEnabled). An embedded host that owns a
	// Local Network permission flow passes false here rather than over
	// HTTP: a standalone server with an account on disk boots before the
	// listener is up, so a PUT /v1/local-discovery could not precede it.
	LocalDiscovery *bool
	// ControlToken gates the managed control operations (POST/DELETE
	// /v1/auth, POST /v1/shutdown, PUT /v1/local-discovery). Required
	// when Mode is "managed":
	// an in-process host has no stdout handshake to receive a minted
	// one, and without a token any other process on the device could
	// switch the account. Ignored in standalone.
	ControlToken string
}

// validateOptions checks the host-controlled fields that have no
// filesystem side to fail on. Split from assembleConfig so the
// assembly stays infallible.
func validateOptions(opts Options) error {
	mode, err := config.ParseMode(opts.Mode)
	if err != nil {
		return fmt.Errorf("%w: %w", ErrBadOptions, err)
	}
	if mode == config.ModeManaged && strings.TrimSpace(opts.ControlToken) == "" {
		return fmt.Errorf("%w: managed mode requires ControlToken", ErrBadOptions)
	}
	if err := config.ValidateManagedReadPolicy(opts.ManagedReadPolicy); err != nil {
		return fmt.Errorf("%w: %w", ErrBadOptions, err)
	}
	if err := config.ValidateManagedStructuralWriterPolicy(opts.ManagedStructuralWriterPolicy, opts.Mode, opts.ControlToken); err != nil {
		return fmt.Errorf("%w: %w", ErrBadOptions, err)
	}
	if nc := strings.TrimSpace(opts.NodeconfYAML); nc != "" {
		if _, err := config.NodeconfNetworkId([]byte(nc)); err != nil {
			return fmt.Errorf("%w: %w", ErrBadOptions, err)
		}
	}
	return nil
}

// assembleConfig builds the embedded boot config from validated Options.
// Split from Start so the assembly rules (index policy, headless,
// push-node threading) are unit-testable without booting an engine.
func assembleConfig(opts Options) config.Config {
	cfg := config.Defaults()
	cfg.DataDir = opts.DataDir
	cfg.Listen.Addr = opts.ListenAddr
	// Already validated by Start; "" normalizes to standalone.
	cfg.Mode, _ = config.ParseMode(opts.Mode)
	// Trimmed so a whitespace-only string counts as "not supplied" and
	// falls through to config's embedded production default, rather than
	// reaching any-sync as an unparseable conf.
	cfg.Network.Nodeconf = strings.TrimSpace(opts.NodeconfYAML)
	cfg.Network.ManagedReadPolicy = opts.ManagedReadPolicy
	cfg.ManagedStructuralWriterPolicy = opts.ManagedStructuralWriterPolicy
	// FTS-only index policy, not a host parameter: "none" makes the
	// embedder factory return a true-nil, so no vector pipeline runs
	// in-process. Index.Enabled keeps its config.Defaults() value (on).
	cfg.Index.Embedder = "none"
	// Every in-process boot is headless — no /ui debug harness, no
	// advertising log.
	cfg.WebUI.Enabled = false
	// Push node: plain field fill — the config.Push tristate does
	// the enablement on its own (nil Enabled + non-empty PeerId + addrs ⇒
	// Active). Empty inputs leave the defaults for ApplyPushDefaults.
	cfg.Push.PeerId = opts.PushPeerId
	cfg.Push.Addrs = splitAddrs(opts.PushAddrs)
	cfg.P2P.LocalDiscovery = opts.LocalDiscovery
	// Same rule the CLI gets from config.Load: a host that supplied
	// neither a push node nor a network lands on the production pair.
	config.ApplyPushDefaults(&cfg)
	// Global p2p rides the same pairing: a host that supplied no
	// NodeconfYAML gets the layer, and GlobalP2PEnabled is how it says
	// otherwise, since this path reads neither a config file nor ANY_* env.
	config.ApplyGlobalP2PDefaults(&cfg)
	if opts.GlobalP2PEnabled != nil {
		v := *opts.GlobalP2PEnabled
		cfg.P2P.Global.Enabled = &v
	}
	return cfg
}

// splitAddrs splits a comma-separated address list into trimmed,
// non-empty entries — the same semantics config's ANY_PUSH_ADDRS
// parsing applies, kept here so both mobile shims share one
// implementation instead of each parsing host input.
func splitAddrs(v string) []string {
	if v == "" {
		return nil
	}
	parts := strings.Split(v, ",")
	out := make([]string, 0, len(parts))
	for _, p := range parts {
		if p = strings.TrimSpace(p); p != "" {
			out = append(out, p)
		}
	}
	return out
}

// Start boots the embedded server with its data under opts.DataDir,
// listening on opts.ListenAddr, joining the network described by
// opts.NodeconfYAML (see Options for the full input contract). It blocks
// until the listener binds — returning the bound address — or boot fails,
// returning one of the package's typed errors (ErrAlreadyRunning,
// ErrBadDataDir, ErrBadOptions or a *BootError); Code maps it.
func Start(opts Options) (string, error) {
	return startEmbeddedWithBinding(opts, nil)
}

// The original lifecycle remains shared by legacy and network-bound starts.
// A non-nil binding requests the independent identity of this exact boot.
func startEmbeddedWithBinding(opts Options, binding *BoundStartResult) (string, error) {
	return startEmbeddedWithRunner(opts, binding, func(ctx context.Context, cfg config.Config, options server.RunOptions) error {
		return server.RunWith(ctx, cfg, options)
	})
}

// The runner seam is private. Production always supplies canonical RunWith;
// controlled tests can hold the pre-Ready and teardown boundaries without a
// package-global runner override or another lifecycle implementation.
type embeddedRunFunc func(context.Context, config.Config, server.RunOptions) error

func startEmbeddedWithRunner(opts Options, binding *BoundStartResult, run embeddedRunFunc) (string, error) {
	// Reject only a new invalid experiment selection before taking the
	// original lifecycle reservation or waiting for an earlier drain.
	// Disabled legacy starts retain all original validation/order below.
	if err := config.ValidateManagedStructuralWriterPolicy(opts.ManagedStructuralWriterPolicy, opts.Mode, opts.ControlToken); err != nil {
		return "", fmt.Errorf("%w: %w", ErrBadOptions, err)
	}
	debug.SetMemoryLimit(gomemlimitBytes)

	// Reserve ownership before releasing the lock, including while waiting for
	// a previous drain or validating options. A second native export cannot
	// launch another engine in the interval before Ready publishes an address.
	handleMu.Lock()
	if handle != nil {
		handleMu.Unlock()
		return "", ErrAlreadyRunning
	}
	prev := stopping
	ctx, cancel := context.WithCancel(context.Background())
	h := &serverHandle{cancel: cancel, done: make(chan struct{})}
	handle = h
	handleMu.Unlock()

	runStarted := false
	defer func() {
		if !runStarted {
			cancel()
			finishEmbeddedHandle(h)
		}
	}()

	// A cancelled pending start still owns its done barrier until the prior
	// engine is fully drained. Closing it early would let a later restart
	// bypass that engine's teardown through an already-completed barrier.
	if prev != nil {
		<-prev
	}
	if err := ctx.Err(); err != nil {
		return "", &BootError{Err: err}
	}
	if opts.DataDir == "" {
		return "", ErrBadDataDir
	}
	if err := validateOptions(opts); err != nil {
		return "", err
	}
	cfg := assembleConfig(opts)
	if binding != nil {
		networkID, err := pinBoundNetwork(&cfg)
		if err != nil {
			return "", err
		}
		binding.NetworkID = networkID
	}
	if err := ctx.Err(); err != nil {
		return "", &BootError{Err: err}
	}
	if _, err := config.EnsureDataDir(opts.DataDir); err != nil {
		return "", fmt.Errorf("%w: %w", ErrBadDataDir, err)
	}
	if err := ctx.Err(); err != nil {
		return "", &BootError{Err: err}
	}

	ready := make(chan string, 1)
	runErr := make(chan error, 1)
	runStarted = true
	go func() {
		defer func() {
			cancel()
			finishEmbeddedHandle(h)
		}()
		runErr <- run(ctx, cfg, server.RunOptions{
			Ready:        func(addr string) { ready <- addr },
			ControlToken: strings.TrimSpace(opts.ControlToken),
		})
	}()

	select {
	case addr := <-ready:
		handleMu.Lock()
		current := handle == h && ctx.Err() == nil
		if current {
			h.addr = addr
		}
		handleMu.Unlock()
		if !current {
			// Stop may have cancelled this start while Ready was pending.
			// Its late address must never become the current engine handle.
			cancel()
			<-h.done
			err := <-runErr
			if err == nil {
				err = ctx.Err()
			}
			return "", &BootError{Err: err}
		}
		return addr, nil
	case err := <-runErr:
		cancel()
		<-h.done
		if err == nil {
			err = errors.New("server exited without binding")
		}
		return "", &BootError{Err: err}
	case <-ctx.Done():
		<-h.done
		err := <-runErr
		if err == nil {
			err = ctx.Err()
		}
		return "", &BootError{Err: err}
	}
}

// Exactly one path owns this completion: the Start defer before a runner is
// launched, or the runner goroutine after RunWith has returned. It clears only
// this generation, never a later reservation or a later drain barrier.
func finishEmbeddedHandle(h *serverHandle) {
	handleMu.Lock()
	defer handleMu.Unlock()
	if handle == h {
		handle = nil
	}
	if stopping == h.done {
		stopping = nil
	}
	close(h.done)
}

// Stop cancels the current running or pending start. Both stop modes retain its
// drain barrier before clearing the handle, so a restart waits for full native
// teardown. Graceful Stop also waits for an already pending hard-stop drain.
// Non-graceful Stop never waits for validation, startup or engine shutdown.
func Stop(graceful bool) {
	handleMu.Lock()
	h := handle
	if h == nil {
		prev := stopping
		handleMu.Unlock()
		if graceful && prev != nil {
			<-prev
		}
		return
	}
	handle = nil
	stopping = h.done
	handleMu.Unlock()

	h.cancel()
	if graceful {
		<-h.done
	}
}

// StopNow hard-stops the server and returns promptly (well under 1s): it
// cancels the run context to force the listener closed but does NOT wait
// for a clean drain. The iOS beginBackgroundTask expiration handler calls
// this synchronously, so it must not block on shutdown.
func StopNow() { Stop(false) }

// Address returns the actually-bound listen address (host:port). Differs
// from the listenAddr passed to Start when ":0" was used and the OS
// picked a port. Empty when the server is not running.
func Address() string {
	handleMu.Lock()
	defer handleMu.Unlock()
	if handle == nil {
		return ""
	}
	return handle.addr
}

// Version returns the build-stamped version string ("any <version>
// (commit <sha>, built <ts>)").
func Version() string { return version.String() }
