//go:build pinkha_loaded_account_witness

package core

import (
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/anytype-heart/core/application"
	"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/capturecontrol"
)

var ErrPinkhaNativeSourceCapture = errors.New("native source capture descriptor unavailable")

type pinkhaNativeSourceCaptureDescriptor struct {
	Contract                           string `json:"contract"`
	RequestID                          string `json:"requestID"`
	SourceAccountID                    string `json:"sourceAccountID"`
	SourceSpaceID                      string `json:"sourceSpaceID"`
	PrivateBundleDirectory             string `json:"privateBundleDirectory"`
	ManifestSHA256                     string `json:"manifestSHA256"`
	SourceRowsSHA256                   string `json:"sourceRowsSHA256"`
	NativeTrees                        int    `json:"nativeTrees"`
	CapturedObjects                    int    `json:"capturedObjects"`
	CapturedFiles                      int    `json:"capturedFiles"`
	AccountSessionAuthorizedAtCapture  bool   `json:"accountSessionAuthorizedAtCapture"`
	CapturedSnapshotsBoundToCheckpoint bool   `json:"capturedSnapshotsBoundToCheckpoint"`
	CurrentFilePayloadCompleteness     bool   `json:"currentFilePayloadCompleteness"`
	OriginalNativeHistoryRowsRetained  bool   `json:"originalNativeHistoryRowsRetained"`
	PermitsDestinationWrites           bool   `json:"permitsDestinationWrites"`
}

// PinkhaCaptureLoadedAccountSource uses only the current real application.
// The result describes the native immutable capture, not a reusable session or
// semantic migration admission. No raw source contents or token enter the reply.
func (mw *Middleware) PinkhaCaptureLoadedAccountSource(ctx context.Context, token, accountID, spaceID, privateDirectory, requestID string) ([]byte, error) {
	validIdentity := func(value string) bool {
		return len(value) > 0 && len(value) <= 4096 && utf8.ValidString(value) && !strings.ContainsRune(value, 0)
	}
	if mw == nil || mw.applicationService == nil || ctx == nil ||
		len(token) == 0 || len(token) > 16<<10 || !validIdentity(accountID) ||
		!validIdentity(spaceID) || !validIdentity(privateDirectory) || !capturecontrol.ValidRequestID(requestID) {
		return nil, capturecontrol.ErrInvalidRequest
	}
	captured, err := mw.applicationService.CaptureLoadedAccountSpaceWitness(ctx, token,
		application.LoadedAccountSpaceWitnessRequest{
			Source: application.LoadedAccountWitnessRequest{
				AccountID: accountID, SpaceID: spaceID, Limits: localstorewitness.DefaultLimits(),
			},
			PrivateDirectory: privateDirectory,
		})
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	receipt, err := captured.Receipt()
	if err != nil {
		return nil, err
	}
	directory := captured.PrivateBundleDirectory()
	raw, digest, err := capturecontrol.ReadPrivateManifest(directory)
	if err != nil {
		return nil, err
	}
	var manifest application.NativeSourceBundleManifest
	if err := json.Unmarshal(raw, &manifest); err != nil {
		return nil, errors.Join(ErrPinkhaNativeSourceCapture, err)
	}
	// Compare against the in-memory result owned by the real native capture;
	// filesystem JSON cannot substitute its own authorization receipt.
	if manifest.Contract != "pinkha-native-whole-source-bundle-v1" ||
		!reflect.DeepEqual(manifest.Receipt, receipt) ||
		!receipt.AccountSessionAuthorizedAtFinalCapture ||
		!receipt.CapturedSnapshotsBoundToUnchangedCheckpoint {
		return nil, ErrPinkhaNativeSourceCapture
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	rawDescriptor, err := json.Marshal(pinkhaNativeSourceCaptureDescriptor{
		Contract: "pinkha-native-source-capture-v1", RequestID: requestID,
		SourceAccountID: accountID, SourceSpaceID: spaceID,
		PrivateBundleDirectory: directory, ManifestSHA256: digest,
		SourceRowsSHA256: manifest.SourceRows.SHA256,
		NativeTrees:      receipt.NativeTrees, CapturedObjects: receipt.CapturedObjects,
		CapturedFiles:                      receipt.CapturedFiles,
		AccountSessionAuthorizedAtCapture:  receipt.AccountSessionAuthorizedAtFinalCapture,
		CapturedSnapshotsBoundToCheckpoint: receipt.CapturedSnapshotsBoundToUnchangedCheckpoint,
		CurrentFilePayloadCompleteness:     receipt.CurrentFilePayloadCompleteness,
		OriginalNativeHistoryRowsRetained:  receipt.OriginalNativeHistoryRowsRetained,
		PermitsDestinationWrites:           false,
	})
	if err != nil {
		return nil, err
	}
	checkpoint, err := captured.SourceCheckpoint()
	if err != nil {
		return nil, err
	}
	if err := pinkhaCapturedSources.Put(token, requestID, digest, checkpoint); err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		pinkhaCapturedSources.Forget(token, requestID)
		return nil, err
	}
	return rawDescriptor, nil
}
