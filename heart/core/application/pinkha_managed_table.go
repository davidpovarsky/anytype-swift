//go:build pinkha_loaded_account_witness

package application

import (
	"context"
	"crypto/sha256"
	"errors"
	"reflect"

	"github.com/anyproto/any-sync/app"

	"github.com/anyproto/anytype-heart/core/event"
	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space"
)

// ObserveLoadedTable retains the original application and full native session
// through this pure read. It uses no external owner, checker or authorization
// callback. The existing account/lease/wallet and token validators remain the
// authority; comparison IDs in Request cannot manufacture a native owner.
func (s *Service) ObserveLoadedTable(ctx context.Context, token string, request contract.Request) (*contract.Observation, error) {
	if s == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	if err := contract.ValidateToken(token); err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if !s.lock.TryRLock() {
		return nil, contract.ErrBusy
	}
	defer s.lock.RUnlock()
	if !s.appSessionsLock.TryLock() {
		return nil, contract.ErrBusy
	}
	defer s.appSessionsLock.Unlock()
	currentApp := s.app
	wallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	lease := s.accountLease
	if err := s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	component := currentApp.Component(space.CName)
	result, err := space.ObserveLoadedTable(ctx, component, request)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if s.app != currentApp || s.accountLease != lease || currentApp.Component(space.CName) != component ||
		result == nil || result.AccountID != request.AccountID || result.SpaceID != request.SpaceID ||
		result.ObjectID != request.ObjectID || result.TableID != request.TableID {
		return nil, contract.ErrOwner
	}
	finalWallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	if finalWallet != wallet {
		return nil, contract.ErrOwner
	}
	if err := s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	result.Capabilities.AccountSessionAuthorizedAtCapture = true
	return result, nil
}

// This private value is constructed only after the original held lifecycle,
// account and Full-session admission. It is never returned to a native client.
// No scalar generation is invented: the actual app and original session
// service identities plus validated token digest bind the pending capture.
type managedTableWriterSession struct {
	application *app.App
	sessions session.Service
	digest [sha256.Size]byte
	event session.Context
	observation *contract.WriterNativeCallObservation
}

func (binding *managedTableWriterSession) NativeTableApplication() *app.App { return binding.application }
func (binding *managedTableWriterSession) NativeTableSessions() session.Service { return binding.sessions }
func (binding *managedTableWriterSession) NativeTableTokenDigest() [sha256.Size]byte { return binding.digest }
func (binding *managedTableWriterSession) NativeTableEventContext() session.Context { return binding.event }
func (binding *managedTableWriterSession) NativeTableCallObservation() *contract.WriterNativeCallObservation { return binding.observation }

func (s *Service) ManageLoadedTable(ctx context.Context, token string, call contract.WriterCall) (*contract.WriterTransportOutcome, error) {
	if s == nil || ctx == nil { return nil, contract.ErrUnavailable }
	if err := call.Validate(); err != nil { return nil, err }
	if err := contract.ValidateToken(token); err != nil { return nil, err }
	if err := ctx.Err(); err != nil { return nil, err }
	if !s.lock.TryRLock() { return nil, contract.ErrBusy }
	defer s.lock.RUnlock()
	if !s.appSessionsLock.TryLock() { return nil, contract.ErrBusy }
	defer s.appSessionsLock.Unlock()
	scope := call.Scope()
	currentApp := s.app
	wallet, err := s.loadedWitnessAccountLocked(scope.AccountID)
	if err != nil { return nil, err }
	lease, nativeSessions := s.accountLease, s.sessions
	if err = s.validateLoadedWitnessSessionLocked(token); err != nil { return nil, err }
	component := currentApp.Component(space.CName)
	// Capture this actual sender while the existing Service gate is held. The
	// selected method of these two exact built-ins cannot call a user callback.
	// Never GetEventSender here: a nested RLock can wait behind a lifecycle writer.
	sender := s.eventSender
	if call.Action() == contract.WriterApply && !managedTableOriginalWriterSender(sender) { return nil, contract.ErrWriterEventSender }
	observation := &contract.WriterNativeCallObservation{}
	binding := &managedTableWriterSession{application: currentApp, sessions: nativeSessions,
		digest: sha256.Sum256([]byte(token)), event: session.NewContext(session.WithSession(token)), observation: observation}
	result, operationErr := space.ManageLoadedTable(ctx, component, binding, call)
	// Every lower loader/Space/Page/tree/ACL defer has now unwound. Retain the
	// command observation before any later owner/readback/representation refusal.
	outcome := contract.NewWriterTransportOutcome(call, observation)
	outcome.AddOperationError(operationErr)
	ownerErr := ctx.Err()
	if ownerErr == nil && (s.app != currentApp || s.accountLease != lease || s.sessions != nativeSessions ||
		currentApp.Component(space.CName) != component) { ownerErr = contract.ErrOwner }
	if ownerErr == nil {
		finalWallet, walletErr := s.loadedWitnessAccountLocked(scope.AccountID)
		ownerErr = walletErr
		if ownerErr == nil && finalWallet != wallet { ownerErr = contract.ErrOwner }
	}
	if ownerErr == nil { ownerErr = s.validateLoadedWitnessSessionLocked(token) }
	if ownerErr != nil { outcome.AddError("owner", "native-owner-refused") }
	if operationErr == nil && ownerErr == nil && result != nil {
		result.NativeOwnerAuthorized = true
		outcome.Result = result
	} else if operationErr == nil && ownerErr == nil {
		operationErr = contract.ErrWriterBinding
		outcome.AddOperationError(operationErr)
	}
	// Event eligibility comes only from THIS fresh Apply's original nil return.
	// Later readback/ACK/result encoding errors neither create nor erase it.
	// The original callback sender's other-session method is a literal no-op;
	// the original gRPC sender only offers to its existing per-session queues.
	if observation.CommandSucceeded() {
		nativeEvent := observation.OriginalResponseEvent()
		switch {
		case ownerErr != nil:
			outcome.AddError("publication", "native-owner-refused")
		case !managedTableOriginalWriterSender(s.eventSender) || s.eventSender != sender:
			outcome.AddError("publication", "native-sender-refused")
		case nativeEvent == nil:
			outcome.AddError("publication", "native-event-unavailable")
		default:
			sender.BroadcastToOtherSessions(token, &pb.Event{Messages: nativeEvent.Messages, ContextId: nativeEvent.ContextId})
			outcome.OtherSessionsState = "attempted"
		}
	}
	// An admitted outcome always survives as a value, even with the original
	// diagnostic error. The clientlibrary wrapper serializes this value instead
	// of taking an error-only branch and losing a successful command's events.
	return outcome, errors.Join(observation.CommandError(), operationErr, ownerErr)
}

func managedTableOriginalWriterSender(sender event.Sender) bool {
	actual := reflect.TypeOf(sender)
	if actual == nil || actual.Kind() != reflect.Pointer || reflect.ValueOf(sender).IsNil() ||
		actual.Elem().PkgPath() != "github.com/anyproto/anytype-heart/core/event" { return false }
	// GrpcSender is absent under the original nogrpcserver/_test profiles.
	// Concrete identity remains closed without referencing a missing symbol.
	return actual.Elem().Name() == "CallbackSender" || actual.Elem().Name() == "GrpcSender"
}

// RetrieveLoadedTableCapture is a separate read of an already retained slot.
// The same original app/account/lease/Full-session gates remain held while all
// lower loaded-owner gates run and unwind. No sender is read or invoked, and no
// fresh capture or command can be dispatched by its distinct call type.
func (s *Service) RetrieveLoadedTableCapture(ctx context.Context, token string, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	if s == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if err := contract.ValidateToken(token); err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if !s.lock.TryRLock() {
		return nil, contract.ErrBusy
	}
	defer s.lock.RUnlock()
	if !s.appSessionsLock.TryLock() {
		return nil, contract.ErrBusy
	}
	defer s.appSessionsLock.Unlock()
	scope := call.Scope()
	currentApp := s.app
	wallet, err := s.loadedWitnessAccountLocked(scope.AccountID)
	if err != nil {
		return nil, err
	}
	lease, nativeSessions := s.accountLease, s.sessions
	if err = s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	component := currentApp.Component(space.CName)
	// Reuse only the actual private application binding. Its empty per-call
	// observation is not a pending capture or permission to emit any event.
	binding := &managedTableWriterSession{application: currentApp, sessions: nativeSessions,
		digest: sha256.Sum256([]byte(token)), event: session.NewContext(session.WithSession(token)),
		observation: &contract.WriterNativeCallObservation{}}
	result, err := space.RetrieveLoadedTableCapture(ctx, component, binding, call)
	if err != nil {
		return nil, err
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if s.app != currentApp || s.accountLease != lease || s.sessions != nativeSessions ||
		currentApp.Component(space.CName) != component || result == nil ||
		result.OperationID != call.Capture().OperationID || result.CaptureInputSHA256 != call.InputSHA256() {
		return nil, contract.ErrOwner
	}
	finalWallet, err := s.loadedWitnessAccountLocked(scope.AccountID)
	if err != nil {
		return nil, err
	}
	if finalWallet != wallet {
		return nil, contract.ErrOwner
	}
	if err = s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	result.NativeOwnerAuthorized = true
	return result, nil
}
