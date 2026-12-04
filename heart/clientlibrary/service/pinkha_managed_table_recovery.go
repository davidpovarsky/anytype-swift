//go:build pinkha_loaded_account_witness && pinkha_heart_table_row_header_experiment && pinkha_heart_table_capture_retrieval_experiment

package service

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// This separate dormant export retrieves existing unattempted DATA only. The
// original four writer exports/actions/transport remain unchanged. No generated
// header, linked artifact or profile is inferred by this source declaration.
func PinkhaRetrieveLoadedTableRowHeaderCapture(token, captureJSON string) (string, error) {
	if err := contract.ValidateToken(token); err != nil {
		return "", err
	}
	call, err := contract.DecodeCaptureRecoveryCall(captureJSON)
	if err != nil {
		return "", err
	}
	result, err := mw.PinkhaRetrieveLoadedTableCapture(context.Background(), token, call)
	if err != nil {
		return "", err
	}
	return contract.EncodeCaptureRecoveryResult(call, result)
}
