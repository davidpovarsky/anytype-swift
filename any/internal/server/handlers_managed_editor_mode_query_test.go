package server

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
	"github.com/stretchr/testify/require"
)

// Request syntax is refused before any native owner/observation is acquired.
// An empty deps instance makes accidental fallthrough to that path observable.
func TestManagedEditorModeRejectsRawQueryBeforeObservation(t *testing.T) {
	for _, test := range []struct {
		name  string
		query string
	}{
		{"explicit-empty", "?"},
		{"malformed-key", "?%zz"},
		{"malformed-value", "?mode=%zz"},
		{"truncated-escape", "?mode=%"},
		{"semicolon", "?;"},
		{"empty-pairs", "?&&"},
		{"ordinary-parameter", "?legacy=true"},
	} {
		t.Run(test.name, func(t *testing.T) {
			request := httptest.NewRequest(http.MethodGet,
				"/v1/pinkha/bound/spaces/unused-space/managed-documents/unused-object/editor-mode"+test.query, nil)
			recorder := httptest.NewRecorder()
			c := echo.New().NewContext(request, recorder)
			d := &deps{}
			require.NoError(t, d.boundManagedEditorMode(c))
			require.Equal(t, http.StatusBadRequest, recorder.Code)
			var failure api.ErrorEnvelope
			require.NoError(t, json.Unmarshal(recorder.Body.Bytes(), &failure))
			require.Equal(t, "request.invalid_field", failure.Error.Code)
		})
	}
}
