package server

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/labstack/echo/v4"

	"github.com/anyproto/any-sync-sdk/space"

	"github.com/anyproto/any/internal/api"
)

// The native tree checks the current ACL again at AddContent. A stale open
// handle must expose the same typed refusal as the ACL boundary, without
// returning its wrapped internal diagnostic to the client.
func TestSdkOpError_NativeACLPermissionBoundary(t *testing.T) {
	for _, test := range []struct {
		name   string
		err    error
		status int
		code   string
	}{
		{"native", list.ErrInsufficientPermissions, http.StatusForbidden, "acl.forbidden"},
		{"wrapped_native", fmt.Errorf("object: AddContent: private-native-detail: %w", list.ErrInsufficientPermissions), http.StatusForbidden, "acl.forbidden"},
		{"joined_native", errors.Join(errors.New("private-native-detail"), list.ErrInsufficientPermissions), http.StatusForbidden, "acl.forbidden"},
		{"reader", fmt.Errorf("modify: %w", space.ErrReadOnlySpace), http.StatusForbidden, "space.read_only"},
		{"cancelled", errors.Join(context.Canceled, list.ErrInsufficientPermissions), http.StatusServiceUnavailable, "server.unavailable"},
		{"untyped_lookalike", errors.New("object: AddContent: insufficient permissions"), http.StatusInternalServerError, "internal"},
	} {
		t.Run(test.name, func(t *testing.T) {
			e := echo.New()
			recorder := httptest.NewRecorder()
			c := e.NewContext(httptest.NewRequest(http.MethodPost, "/", nil), recorder)
			if err := sdkOpError(c, test.err, map[string]any{"spaceId": "requested-space"}); err != nil {
				t.Fatal(err)
			}
			if recorder.Code != test.status {
				t.Fatalf("status = %d, want %d; body = %s", recorder.Code, test.status, recorder.Body.String())
			}
			var envelope api.ErrorEnvelope
			if err := json.Unmarshal(recorder.Body.Bytes(), &envelope); err != nil {
				t.Fatal(err)
			}
			if envelope.Error.Code != test.code {
				t.Fatalf("code = %q, want %q", envelope.Error.Code, test.code)
			}
			if strings.Contains(recorder.Body.String(), "private-native-detail") {
				t.Fatal("native diagnostic leaked through the public envelope")
			}
			if test.code == "acl.forbidden" && envelope.Error.Details["spaceId"] != "requested-space" {
				t.Fatal("known requested space identity was dropped")
			}
		})
	}
}
