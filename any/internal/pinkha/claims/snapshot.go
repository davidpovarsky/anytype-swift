package claims

import (
	"context"
	"encoding/json"
	"slices"
	"strings"

	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

const MaxSnapshotRecords = 10000
const MaxSnapshotBytes = 16 * 1024 * 1024

// WorkspaceSnapshot contains the entire canonical native claim history in one
// current-authority snapshot, including all logical variants and predecessors.
// Complete is true only on success. Bounds never return a partial record list.
// Target eligibility and semantic projection are separate native read routes.
type WorkspaceSnapshot struct {
	Contract     string            `json:"contract"`
	SpaceID      string            `json:"spaceId"`
	RootObjectID string            `json:"rootObjectId"`
	Dataset      string            `json:"dataset"`
	Complete     bool              `json:"complete"`
	Limit        int               `json:"limit"`
	Records      []json.RawMessage `json:"records"`
	Readiness    Readiness         `json:"readiness"`
}

// ReadWorkspaceSnapshot returns nil only when a caller supplied exactly the
// generation just revalidated under current ACL and the native tree lock.
// Subscriptions use this to coalesce state notifications without scanning all
// immutable claims on every heartbeat. A new connection always supplies "".
func ReadWorkspaceSnapshot(ctx context.Context, sp space.Space, rootID string, limit int, previous string) (*WorkspaceSnapshot, error) {
	if limit < 1 || limit > MaxSnapshotRecords {
		return nil, ErrInvalid
	}
	var result *WorkspaceSnapshot
	err := space.NativeReadSnapshot(ctx, sp, []string{rootID}, func(view handler.NativeReadView) error {
		ready := readiness(view, "complete", nil)
		if previous != "" && previous == ready.Generation {
			return nil
		}
		rows, err := view.Query(rootID, Dataset, nil, limit+1)
		if err != nil {
			return err
		}
		if len(rows) > limit {
			return ErrReadLimit
		}
		records := make([]json.RawMessage, 0, len(rows))
		size := 0
		for _, row := range rows {
			claim, err := ClaimFromStored(row)
			if err != nil {
				return err
			}
			if claim.Operation.SpaceID != sp.Id() {
				return ErrInvalid
			}
			raw := json.RawMessage(row.String())
			size += len(raw)
			if size > MaxSnapshotBytes {
				return ErrReadLimit
			}
			records = append(records, raw)
		}
		slices.SortFunc(records, func(a, b json.RawMessage) int { return strings.Compare(string(a), string(b)) })
		result = &WorkspaceSnapshot{Contract: ContractID, SpaceID: sp.Id(), RootObjectID: rootID, Dataset: Dataset, Complete: true, Limit: limit, Records: records, Readiness: ready}
		encoded, err := json.Marshal(result)
		if err != nil {
			return err
		}
		if len(encoded) > MaxSnapshotBytes {
			return ErrReadLimit
		}
		return nil
	})
	return result, err
}
