package migrationintent

import "testing"

func TestPreparedIntentRefusesLossyNativeNumbers(t *testing.T) {
	for _, scalar := range []string{"9007199254740993", "1e999999999", "1e-999999999", "1e-400", "0.12345678901234567890123456789"} {
		if ValidateNumbers([]byte(`{"nested":[`+scalar+`]}`)) == nil {
			t.Fatalf("accepted lossy scalar %s", scalar)
		}
	}
	for _, scalar := range []string{"9007199254740992", "1e3", "1000.00", "0.125", "1.3", "-0", "1e-100"} {
		if err := ValidateNumbers([]byte(`{"nested":[` + scalar + `]}`)); err != nil {
			t.Fatalf("rejected supported scalar %s: %v", scalar, err)
		}
	}
}
