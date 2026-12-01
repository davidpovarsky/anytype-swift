package migrationintent

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"math/big"
	"strconv"
	"strings"
)

// ValidateNumbers refuses a JSON scalar whose decimal value would silently
// change in the SDK's float64 anyenc representation. The source bytes still
// remain separate; equivalent spellings such as 1e3 and 1000 are allowed.
// Bounds precede rational parsing, including tiny underflowing exponents.
func ValidateNumbers(raw []byte) error {
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber()
	for {
		token, err := decoder.Token()
		if err == io.EOF {
			return nil
		}
		if err != nil {
			return err
		}
		number, ok := token.(json.Number)
		if !ok {
			continue
		}
		text := string(number)
		if len(text) > 128 {
			return fmt.Errorf("migration numeric scalar exceeds supported precision")
		}
		if i := strings.IndexAny(text, "eE"); i >= 0 {
			exponent, err := strconv.Atoi(text[i+1:])
			if err != nil || exponent < -1000 || exponent > 1000 {
				return fmt.Errorf("migration numeric exponent is unsupported")
			}
		}
		value, err := number.Float64()
		if err != nil || math.IsNaN(value) || math.IsInf(value, 0) {
			return fmt.Errorf("migration numeric scalar is not finite")
		}
		original, ok := new(big.Rat).SetString(text)
		if !ok {
			return fmt.Errorf("migration numeric scalar is invalid")
		}
		native, ok := new(big.Rat).SetString(strconv.FormatFloat(value, 'g', -1, 64))
		if !ok || original.Cmp(native) != 0 {
			return fmt.Errorf("migration numeric scalar would lose precision in native storage")
		}
	}
}
