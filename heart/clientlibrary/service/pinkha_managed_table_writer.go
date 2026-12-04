//go:build pinkha_loaded_account_witness && pinkha_heart_table_row_header_experiment

package service

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// These source-only experimental entries use the existing middleware and real
// Full unassociated session. No current artifact/profile enables this separate
// build condition. Enabling the old observation tag alone exposes no writer.
func PinkhaCaptureLoadedTableRowHeader(token, captureJSON string) (string, error) {
	return pinkhaManagedTableWriter(token, captureJSON, contract.WriterCapture)
}

// The caller must durably retain Capture's Result.RetainedRequest bytes in its
// existing outbox before Apply, not the surrounding transport JSON. Native does
// not accept or manufacture a hostDurable flag.
func PinkhaApplyLoadedTableRowHeader(token, retainedJSON string) (string, error) {
	return pinkhaManagedTableWriter(token, retainedJSON, contract.WriterApply)
}

func PinkhaLoadedTableRowHeaderStatus(token, retainedJSON string) (string, error) {
	return pinkhaManagedTableWriter(token, retainedJSON, contract.WriterStatus)
}

func PinkhaDiscardLoadedTableRowHeaderCapture(token, retainedJSON string) (string, error) {
	return pinkhaManagedTableWriter(token, retainedJSON, contract.WriterDiscard)
}

func pinkhaManagedTableWriter(token, raw string, action contract.WriterAction) (string, error) {
	if err := contract.ValidateToken(token); err != nil { return "", err }
	call, err := contract.DecodeWriterCall(action, raw)
	if err != nil { return "", err }
	outcome, err := mw.PinkhaManageLoadedTable(context.Background(), token, call)
	if outcome == nil { return "", err }
	// A fresh attempt can carry a successful original event and a separate
	// failed readback/result. Never discard that value through a Go-error-only
	// return. The independent closed outcome retains every phase's semantics.
	return contract.EncodeWriterTransportOutcome(call, outcome), nil
}
