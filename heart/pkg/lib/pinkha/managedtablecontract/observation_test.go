//go:build pinkha_loaded_account_witness

package managedtablecontract

import (
	"encoding/json"
	"errors"
	"strings"
	"testing"
)

func TestManagedTableObservationClosedWire(t *testing.T) {
	valid := "{\"contract\":\"" + ObservationContract + "\",\"accountID\":\"account\",\"spaceID\":\"space\",\"objectID\":\"object\",\"tableID\":\"table\"}"
	request, err := DecodeRequest(valid)
	if err != nil || request.TableID != "table" {
		t.Fatalf("closed request refused: %+v, %v", request, err)
	}
	for _, raw := range []string{
		valid + " {}", strings.Replace(valid, "\"tableID\":\"table\"", "\"tableID\":null", 1),
		strings.Replace(valid, "\"tableID\":\"table\"", "\"tableID\":\"table\",\"tableID\":\"other\"", 1),
		strings.Replace(valid, "\"tableID\":\"table\"", "\"tableID\":\"table\",\"owner\":true", 1),
		strings.Replace(valid, ",\"tableID\":\"table\"", "", 1),
		strings.Replace(valid, "\"tableID\":\"table\"", "\"tableID\":\"\\u0000\"", 1),
		strings.Replace(valid, ObservationContract, "other-contract", 1),
		strings.Repeat(" ", MaximumRequestBytes+1),
	} {
		if _, err := DecodeRequest(raw); !errors.Is(err, ErrRequest) {
			t.Fatal("unclosed or invalid request accepted:", raw, err)
		}
	}
	if err := ValidateToken(strings.Repeat("t", MaximumTokenBytes+1)); !errors.Is(err, ErrRequest) {
		t.Fatal("unbounded token accepted:", err)
	}
	result := NewObservation(request)
	if _, err := EncodeObservation(result); !errors.Is(err, ErrOwner) {
		t.Fatal("unadmitted observation encoded:", err)
	}
	result.Capabilities.AlreadyLoaded = true
	result.Capabilities.AccountSessionAuthorizedAtCapture = true
	result.Capabilities.ACLReadAuthorizedAtCapture = true
	result.Snapshot.Blocks = []NativeBlock{}
	raw, err := EncodeObservation(result)
	if err != nil {
		t.Fatal(err)
	}
	var wire map[string]json.RawMessage
	if err := json.Unmarshal([]byte(raw), &wire); err != nil || len(wire) != 9 {
		t.Fatal("response key set changed:", err, len(wire))
	}
	if !strings.Contains(raw, "\"operations\":[]") || !strings.Contains(raw, "\"topology\":null") ||
		!strings.Contains(raw, "\"mutationAvailable\":false") ||
		!strings.Contains(raw, "\"statePersistenceVerified\":false") {
		t.Fatal("read-only or empty/null wire shape changed:", raw)
	}
	result.Capabilities.MutationAvailable = true
	if _, err := EncodeObservation(result); !errors.Is(err, ErrOwner) {
		t.Fatal("mutation authority was emitted by observation encoder:", err)
	}
}
