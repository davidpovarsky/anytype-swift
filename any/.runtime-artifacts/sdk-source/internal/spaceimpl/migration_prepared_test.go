package spaceimpl

import (
	"encoding/json"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func TestPreparedMigrationKeepsNumberTokensForSpecRecovery(t *testing.T) {
	var options space.CreateObjectOpts
	require.NoError(t, decodeMigrationSpec([]byte(`{"Type":"page","InitialProperties":{"any":{"counter":9007199254740992}}}`), &options))
	require.Equal(t, json.Number("9007199254740992"), options.InitialProperties["any"]["counter"])
	encoded, err := json.Marshal(options)
	require.NoError(t, err)
	require.Contains(t, string(encoded), `"counter":9007199254740992`)
}
