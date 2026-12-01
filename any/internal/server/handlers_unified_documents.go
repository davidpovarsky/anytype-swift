package server

// Unified Documents is an additive authenticated adapter over the existing
// native object, editor, bin and signed history APIs. It owns no document store.

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"net/http"
	"slices"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/bin"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/labstack/echo/v4"
)

const unifiedManagedContract = "unified-managed-mutation-v1"

// Reuse the original native migration parser's exact field, duplicate-key,
// numeric and UTF-8 preflight. A durable intent must have one unambiguous JSON
// meaning before it can become a signed operation fingerprint.
func bindUnifiedBody[T any](c echo.Context) (T, bool) {
	var request T
	raw, err := readBody(c)
	if err != nil || len(raw) == 0 || len(raw) > 1<<20 || strictMigrationJSON(raw, &request) != nil {
		_ = writeError(c, 400, "unified_document.invalid_json", "one bounded, exact typed JSON object is required", nil)
		return request, false
	}
	return request, true
}

// Runtime-specific guards belong to the ORIGINAL captured intent. A retry
// after restart may reconcile that intent, but cannot silently refresh its CAS.
type unifiedManagedMutation struct {
	OperationID         string                     `json:"operationId"`
	LogicalID           string                     `json:"logicalId"`
	Action              string                     `json:"action"`
	IfStartedAt         string                     `json:"ifStartedAt"`
	IfVersion           string                     `json:"ifVersion,omitempty"`
	IfPropertiesVersion json.RawMessage            `json:"ifPropertiesVersion,omitempty"`
	IfApplySeq          uint64                     `json:"ifApplySeq,omitempty"`
	BlockID             string                     `json:"blockId,omitempty"`
	Text                *string                    `json:"text,omitempty"`
	Properties          map[string]json.RawMessage `json:"properties,omitempty"`
	ReconcileOnly       bool                       `json:"reconcileOnly,omitempty"`
}

type unifiedManagedReceipt struct {
	Contract    string          `json:"contract"`
	OperationID string          `json:"operationId"`
	LogicalID   string          `json:"logicalId"`
	ObjectID    string          `json:"objectId"`
	Fingerprint string          `json:"fingerprint"`
	ChangeID    string          `json:"changeId"`
	Dataset     string          `json:"dataset"`
	RecordID    string          `json:"recordId"`
	State       string          `json:"state"`
	Replayed    bool            `json:"replayed"`
	Record      json.RawMessage `json:"record"`
}

func canonicalManagedUUID(value string) bool {
	parsed, err := uuid.Parse(value)
	return err == nil && parsed.String() == value && parsed != uuid.Nil
}

func validateUnifiedMutation(req unifiedManagedMutation) bool {
	if !canonicalManagedUUID(req.OperationID) || !canonicalManagedUUID(req.LogicalID) ||
		req.IfStartedAt == "" || len(req.IfStartedAt) > 128 {
		return false
	}
	if req.Action == "text" {
		return managedWorkspaceID(req.BlockID) && req.Text != nil && utf8.ValidString(*req.Text) &&
			len(*req.Text) <= 65536 && req.IfVersion != "" && len(req.IfVersion) <= 1024 &&
			len(req.IfPropertiesVersion) == 0 && req.IfApplySeq == 0 && len(req.Properties) == 0
	}
	if req.Action != "properties" && req.Action != "trash" && req.Action != "restore" {
		return false
	}
	if req.BlockID != "" || req.Text != nil || req.IfVersion != "" ||
		req.IfApplySeq == 0 || len(req.IfPropertiesVersion) == 0 || len(req.IfPropertiesVersion) > 65536 {
		return false
	}
	if req.Action != "properties" {
		return len(req.Properties) == 0
	}
	if len(req.Properties) == 0 || len(req.Properties) > 4 {
		return false
	}
	for field, raw := range req.Properties {
		switch field {
		case "name", "description", "icon":
			var text string
			if bytes.Equal(bytes.TrimSpace(raw), []byte("null")) || json.Unmarshal(raw, &text) != nil || !utf8.ValidString(text) || len(text) > 16384 {
				return false
			}
		case "tags":
			var tags []string
			if string(raw) == "null" || json.Unmarshal(raw, &tags) != nil || len(tags) > 100 {
				return false
			}
			for _, tag := range tags {
				if !utf8.ValidString(tag) || len(tag) > 512 || strings.TrimSpace(tag) == "" {
					return false
				}
			}
		default:
			return false
		}
	}
	return true
}

func unifiedMutationFingerprint(account, spaceID, objectID string, req unifiedManagedMutation) (string, error) {
	req.ReconcileOnly = false
	raw, err := json.Marshal(struct {
		Contract string                 `json:"contract"`
		Account  string                 `json:"accountId"`
		Space    string                 `json:"spaceId"`
		Object   string                 `json:"objectId"`
		Intent   unifiedManagedMutation `json:"intent"`
	}{unifiedManagedContract, account, spaceID, objectID, req})
	if err != nil {
		return "", err
	}
	// Canonical object-key ordering without converting native sequence numbers
	// to float64. Text and opaque values are never Unicode-normalized.
	var canonical any
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber()
	if err := decoder.Decode(&canonical); err != nil {
		return "", err
	}
	raw, err = json.Marshal(canonical)
	if err != nil {
		return "", err
	}
	digest := sha256.Sum256(raw)
	return hex.EncodeToString(digest[:]), nil
}

func (d *deps) unifiedManagedCapabilities(c echo.Context) error {
	return d.managedBoundRead(c, false, func(c echo.Context) error {
		return c.JSON(http.StatusOK, map[string]any{
			"contract": "unified-documents-native-v1", "mutations": 1,
			"signedHistory": 1, "recoverableDeletion": 1, "workspaceQuery": 1,
			"mutationStatus": "native-signed-history", "mutationScope": "account-space-object",
			"acknowledgement": "historical-native-commit", "remoteAcknowledgement": false,
			"searchScope": "title-description", "maximumAssetBytes": space.ManagedAssetMaximumBytes,
			"managedSourceBinding": 1, "managedSourceIdentityAdmission": 1,
			"managedSourceAssets": 1, "managedSourceOverflowReads": 1,
			"managedDocumentEditorMode": 1,
		})
	})
}

func (d *deps) unifiedManagedMutate(c echo.Context) error {
	if response, done := d.prepareManagedDocument(c, true); done {
		return response
	}
	req, ok := bindUnifiedBody[unifiedManagedMutation](c)
	if !ok {
		return nil
	}
	if !validateUnifiedMutation(req) {
		return writeError(c, 400, "unified_document.invalid_intent", "a bounded typed mutation and its original CAS are required", nil)
	}
	sp := boundRequestSpace(c)
	eng := boundRequestEngine(c)
	id := c.Param("objectId")
	logicalID, _, err := readBoundManagedIdentity(c, sp, id)
	if err != nil {
		return boundManagedIdentityError(c, err)
	}
	if logicalID != req.LogicalID {
		return writeError(c, 409, "unified_document.identity_mismatch", "logical identity does not match the signed native root", nil)
	}
	fingerprint, err := unifiedMutationFingerprint(eng.account, sp.Id(), id, req)
	if err != nil {
		return err
	}
	trace := "unified-document-operation:" + req.OperationID
	digestTrace := "unified-document-fingerprint:" + fingerprint
	if response, found := d.unifiedManagedReconcile(c, sp, id, req, fingerprint, trace, digestTrace, true); found {
		return response
	}
	if req.ReconcileOnly {
		return writeError(c, 409, "unified_document.unresolved", "no matching signed operation is observable in this native history; do not resend an uncertain intent", nil)
	}
	if response, done := requireLegacyManagedEditor(c); done {
		return response
	}
	if req.IfStartedAt != d.startedAt.Format(time.RFC3339Nano) {
		return writeError(c, 409, "unified_document.engine_restarted", "re-read and explicitly rebase before a new write", nil)
	}
	var result space.ModifyResult
	if req.Action == "text" {
		current, sequence, readErr := markdown.GetWithSequence(c.Request().Context(), sp, id, "editor_blocks")
		if readErr != nil {
			return blockOpError(c, readErr, sp.Id(), id)
		}
		if current.Version != req.IfVersion {
			return writeError(c, 409, "unified_document.conflict", "document changed", nil)
		}
		text, _ := json.Marshal(*req.Text)
		result, err = editor.Patch(c.Request().Context(), sp, id, "editor_blocks", req.BlockID,
			editor.PatchInput{Set: map[string]json.RawMessage{"text": text}, IfUnchangedSince: &sequence,
				TraceIds: []string{trace, digestTrace}})
	} else {
		condition, _ := json.Marshal(map[string]any{"patch": map[string]any{},
			"ifVersion": req.IfPropertiesVersion, "ifApplySeq": req.IfApplySeq, "ifStartedAt": req.IfStartedAt})
		parser := getFastjsonParser()
		defer putFastjsonParser(parser)
		body, parseErr := parser.ParseBytes(condition)
		if parseErr != nil {
			return writeError(c, 400, "unified_document.invalid_intent", "invalid native properties capture", nil)
		}
		sequence, response, done := d.pinkhaPropertyPrecondition(c, sp, id, body)
		if done {
			return response
		}
		var ops []space.Op
		if req.Action == "properties" {
			// NativeObjectPolicy accepts the original property's flat path-map
			// shape. Preserve every unmentioned namespace/field.
			patch := make(map[string]any, len(req.Properties))
			for key, raw := range req.Properties {
				var value any
				_ = json.Unmarshal(raw, &value)
				patch["any."+key] = value
			}
			ops = []space.Op{{Type: space.OpSet, Value: patch}}
		} else {
			// Capture the original membership list. The native strict row CAS
			// below rejects any intervening change; no stale array overwrite.
			row, readErr := sp.Objects().Get(c.Request().Context(), id)
			if readErr != nil {
				return sdkOpError(c, readErr, nil)
			}
			collections := make([]string, 0)
			for _, value := range row.GetArray("any", "collections") {
				if value.GetString() != bin.Id {
					collections = append(collections, value.GetString())
				}
			}
			if req.Action == "trash" {
				collections = append(collections, bin.Id)
				ops = []space.Op{{Type: space.OpSet, Value: map[string]any{
					"any.collections": collections, bin.Id + "." + bin.PropMovedAt: time.Now().UTC(),
					bin.Id + "." + bin.PropMovedBy: eng.account}}}
			} else {
				ops = []space.Op{{Type: space.OpSet, Value: map[string]any{"any.collections": collections}},
					{Type: space.OpUnset, Value: map[string]any{bin.Id: true}}}
			}
		}
		result, err = sp.Modify(c.Request().Context(), space.ModifyBatch{ObjectId: id, Dataset: "objects",
			IfObjectUnchangedSince: &sequence, TraceIds: []string{trace, digestTrace},
			Records: []space.RecordModify{{Id: id, Ops: ops}}})
	}
	if err != nil || len(result.Rejections) != 0 {
		// Another exact caller may have won the same CAS. Reconcile once;
		// never weaken the precondition or manufacture an ACK from current text.
		if response, found := d.unifiedManagedReconcile(c, sp, id, req, fingerprint, trace, digestTrace, true); found {
			return response
		}
		if errors.Is(err, space.ErrPreconditionFailed) {
			return writeError(c, 409, "unified_document.conflict", "native document changed", nil)
		}
		if err != nil {
			return sdkOpError(c, err, nil)
		}
		return writeError(c, 409, "unified_document.rejected", "native schema refused the mutation", nil)
	}
	if response, found := d.unifiedManagedReconcile(c, sp, id, req, fingerprint, trace, digestTrace, false); found {
		return response
	}
	return writeError(c, 503, "unified_document.write_uncertain", "native write was dispatched but its signed receipt is not yet observable", nil)
}

func (d *deps) unifiedManagedReconcile(c echo.Context, sp space.Space, id string, req unifiedManagedMutation,
	fingerprint, trace, digestTrace string, replayed bool) (error, bool) {
	ctx := c.Request().Context()
	history, err := sp.History().ListChanges(ctx, id, space.HistoryFilter{TraceId: trace}, 2, "")
	if err != nil {
		return historyError(c, err), true
	}
	if len(history.Changes) == 0 {
		return nil, false
	}
	if len(history.Changes) != 1 || history.Cursor != "" {
		return writeError(c, 409, "unified_document.ambiguous_operation", "operation identity has multiple native changes", nil), true
	}
	change := history.Changes[0]
	dataset, recordID := "objects", id
	if req.Action == "text" {
		dataset, recordID = "editor_blocks", req.BlockID
	}
	if change.Author != boundRequestEngine(c).account || !slices.Contains(change.TraceIds, digestTrace) || change.Dataset != dataset {
		return writeError(c, 409, "unified_document.operation_collision", "operation identity is bound to different input or signer", nil), true
	}
	// A copied trace on another record is not proof of this intent. These
	// original objects/editor_blocks datasets expose exact plain record IDs.
	if change.GroupSize != 1 || change.Truncated || len(change.Touched) != 1 ||
		change.Touched[0].Dataset != dataset || change.Touched[0].RecordId != recordID {
		return writeError(c, 409, "unified_document.invalid_receipt", "signed operation does not uniquely touch the intended native record", nil), true
	}
	record, err := sp.History().RecordAt(ctx, id, dataset, recordID, change.Version)
	if err != nil {
		return historyError(c, err), true
	}
	if record == nil || record.Get("_deletedAt") != nil {
		return writeError(c, 409, "unified_document.invalid_receipt", "signed operation has no valid historical record", nil), true
	}
	fa := getFastjsonArena()
	defer putFastjsonArena(fa)
	raw := record.FastJson(fa).MarshalTo(nil)
	var decoded map[string]json.RawMessage
	if json.Unmarshal(raw, &decoded) != nil {
		return writeError(c, 500, "unified_document.invalid_receipt", "invalid native historical record", nil), true
	}
	valid := true
	if req.Action == "text" {
		valid = record.GetString("text") == *req.Text
	} else {
		var anyFields map[string]json.RawMessage
		valid = json.Unmarshal(decoded["any"], &anyFields) == nil
		var collections []string
		if valid && len(anyFields["collections"]) > 0 {
			valid = json.Unmarshal(anyFields["collections"], &collections) == nil
		}
		switch req.Action {
		case "trash":
			valid = valid && slices.Contains(collections, bin.Id) && record.GetString(bin.Id, bin.PropMovedBy) == boundRequestEngine(c).account
		case "restore":
			valid = valid && !slices.Contains(collections, bin.Id) && record.Get(bin.Id) == nil
		case "properties":
			for key, value := range req.Properties {
				var expected, actual any
				if json.Unmarshal(value, &expected) != nil || json.Unmarshal(anyFields[key], &actual) != nil {
					valid = false
					break
				}
				a, _ := json.Marshal(expected)
				b, _ := json.Marshal(actual)
				valid = valid && bytes.Equal(a, b)
			}
		}
	}
	if !valid {
		return writeError(c, 409, "unified_document.invalid_receipt", "historical native payload does not match this intent", nil), true
	}
	reader, ok := sp.(space.CurrentReaderAuthority)
	if !ok {
		return writeError(c, 501, "auth.binding_unsupported", "current reader unavailable", nil), true
	}
	if err := reader.CheckCurrentReader(ctx); err != nil {
		return sdkOpError(c, err, nil), true
	}
	return c.JSON(http.StatusOK, unifiedManagedReceipt{Contract: unifiedManagedContract, OperationID: req.OperationID,
		LogicalID: req.LogicalID, ObjectID: id, Fingerprint: fingerprint, ChangeID: change.Version,
		Dataset: dataset, RecordID: recordID, State: "committed", Replayed: replayed, Record: raw}), true
}

type unifiedHistoryRequest struct {
	Limit   int    `json:"limit"`
	Cursor  string `json:"cursor,omitempty"`
	Dataset string `json:"dataset,omitempty"`
}

func (d *deps) unifiedManagedHistory(c echo.Context) error {
	req, ok := bindUnifiedBody[unifiedHistoryRequest](c)
	if !ok {
		return nil
	}
	if req.Limit < 1 || req.Limit > 100 || len(req.Cursor) > 16384 ||
		(req.Dataset != "" && req.Dataset != "objects" && req.Dataset != "editor_blocks") {
		return writeError(c, 400, "unified_document.invalid_history_query", "bounded native document history is required", nil)
	}
	return d.managedBoundRead(c, true, func(c echo.Context) error {
		result, err := boundRequestSpace(c).History().ListChanges(c.Request().Context(), c.Param("objectId"),
			space.HistoryFilter{Dataset: req.Dataset}, req.Limit, req.Cursor)
		if err != nil {
			return historyError(c, err)
		}
		return c.JSON(200, map[string]any{"contract": "unified-documents-history-v1", "changes": result.Changes, "cursor": result.Cursor})
	})
}

func (d *deps) unifiedManagedHistoryView(c echo.Context) error {
	var req struct {
		Version string `json:"version"`
		Dataset string `json:"dataset"`
	}
	value, ok := bindUnifiedBody[struct {
		Version string `json:"version"`
		Dataset string `json:"dataset"`
	}](c)
	if !ok {
		return nil
	}
	req = value
	if !managedWorkspaceID(req.Version) || (req.Dataset != "objects" && req.Dataset != "editor_blocks") {
		return writeError(c, 400, "unified_document.invalid_history_query", "native change version and a document dataset are required", nil)
	}
	return d.managedBoundRead(c, true, func(c echo.Context) error {
		view, err := boundRequestSpace(c).History().ViewAt(c.Request().Context(), c.Param("objectId"), req.Version)
		if err != nil {
			return historyError(c, err)
		}
		defer view.Close()
		records, err := view.Records(c.Request().Context(), req.Dataset)
		if err != nil {
			return historyError(c, err)
		}
		fa := getFastjsonArena()
		defer putFastjsonArena(fa)
		out := make([]json.RawMessage, 0, len(records))
		for _, record := range records {
			out = append(out, record.FastJson(fa).MarshalTo(nil))
			fa.Reset()
		}
		return c.JSON(200, map[string]any{"contract": "unified-documents-history-v1", "version": req.Version, "dataset": req.Dataset, "records": out})
	})
}
