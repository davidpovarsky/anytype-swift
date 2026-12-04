package managedtablecontract

import (
	"bytes"
	"crypto/sha256"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"
)

func retainedIntentRequest() []byte {
	return []byte(`{"contract":"pinkha-heart-owned-table-row-header-v1","operationID":"` + strings.Repeat("a", 64) + `","accountID":"account","spaceID":"space","objectID":"object","rootID":"object","rootSHA256":"` + strings.Repeat("b", 64) + `","expectedHeadIDs":["head"],"tableID":"table","operation":{ "kind":"set-existing-row-header", "rowID":"row", "isHeader":true },"knownModelComparisons":[{"comparisonOnly":true}]}`)
}

func TestManagedTableIntentExactRetainedRequest(t *testing.T) {
	raw := retainedIntentRequest()
	original := bytes.Clone(raw)
	intent, capture, err := IntentForRetainedRequest(raw)
	require.NoError(t, err)
	digest := sha256.Sum256(original)
	require.Equal(t, digest[:], intent.RequestSha256)
	require.Equal(t, []byte(`{ "kind":"set-existing-row-header", "rowID":"row", "isHeader":true }`), intent.OperationBytes)
	clone := CloneIntent(intent)
	raw[0] = '['
	intent.RequestSha256[0] ^= 1
	intent.OperationBytes[0] = '['
	intent.ExpectedHeadIds[0] = "different"
	require.Equal(t, digest[:], clone.RequestSha256)
	require.Equal(t, "head", clone.ExpectedHeadIds[0])
	require.Equal(t, byte('{'), clone.OperationBytes[0])
	require.Equal(t, byte('{'), capture.OperationBytes[0])
	other, _, err := IntentForRetainedRequest(append([]byte(" "), original...))
	require.NoError(t, err)
	require.NotEqual(t, clone.RequestSha256, other.RequestSha256, "identical parsed values cannot replace the retained original bytes")
}

func TestManagedTableIntentClosedRequestRefusals(t *testing.T) {
	valid := string(retainedIntentRequest())
	for _, raw := range []string{
		strings.Replace(valid, `"accountID":"account"`, `"accountID":"account","accountID":"other"`, 1),
		strings.Replace(valid, `"isHeader":true`, `"isHeader":null`, 1),
		strings.Replace(valid, `"expectedHeadIDs":["head"]`, `"expectedHeadIDs":["head","head"]`, 1),
		strings.Replace(valid, `"knownModelComparisons":[{"comparisonOnly":true}]`, `"knownModelComparisons":null`, 1),
		strings.Replace(valid, `"kind":"set-existing-row-header"`, `"kind":"create-table"`, 1),
		valid + `{}`,
	} {
		_, _, err := IntentForRetainedRequest([]byte(raw))
		require.ErrorIs(t, err, ErrIntent)
	}
}
