package spaceimpl

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"slices"

	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.PreparedRenditionService = (*filesAPI)(nil)

func nativeRenditionSpec(requested space.MigrationRenditionSpec) migrationintent.RenditionSpec {
	return migrationintent.RenditionSpec{
		OwnerObjectID: requested.OwnerObjectID, Variant: requested.Variant, Name: requested.Name,
		Mime: requested.Mime, Size: requested.Size, ContentSHA256: requested.ContentSHA256,
		Original: migrationintent.RenditionOriginal{Kind: requested.Original.Kind,
			IntentID: requested.Original.IntentID, Fingerprint: requested.Original.Fingerprint,
			FileID: requested.Original.FileID, SourceKey: requested.Original.SourceKey,
			SpecSHA256: requested.Original.SpecSHA256},
	}
}

func renditionReceipt(e *migrationintent.Rendition, stage, outcome string) space.MigrationRenditionReceipt {
	var spec migrationintent.RenditionSpec
	_ = json.Unmarshal(e.Spec, &spec) // e was strictly admitted by the private ledger.
	result := space.MigrationRenditionReceipt{MigrationReceipt: receipt(&e.Prepared, stage, outcome),
		RenditionContract: migrationintent.RenditionContract, OwnerObjectID: e.OwnerObjectID, FileID: e.RecordIDs[0],
		OriginalIntentID: spec.Original.IntentID, OriginalFileID: e.OriginalFileID, Variant: e.Variant,
		ContentSHA256: e.ContentSHA256, Size: e.Size, Inline: e.Staged == nil,
		LocalFileComplete: stage == "complete" && outcome == "committed"}
	if e.Staged != nil {
		result.RootCID = e.Staged.RootCID
	}
	return result
}

// This finite first route requires the exact full-tier original to have its
// verified local adoption as well as its native committed row. A merely
// uploaded/staged body, foreign native ID or offloaded original is not enough.
// Native authority is separately re-observed under the original/carrier locks.
func (f *filesAPI) renditionOriginalLocalReady(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.Binding, spec migrationintent.RenditionSpec) error {
	original, err := journal.LoadRenditionOriginal(ctx, binding, spec)
	if err != nil {
		return err
	}
	if original.File != nil {
		if f.s.parent.files == nil {
			return errors.New("prepared rendition: files not configured")
		}
		complete, err := f.s.parent.files.MigrationFileAdopted(ctx, f.s.id,
			original.File.RecordIDs[0], original.File.Staged)
		if err != nil {
			return err
		}
		if !complete {
			return migrationintent.ErrObsolete
		}
	}
	return ctx.Err()
}

// Cache inspection precedes the last native original/tag observation. These
// are sequential current observations, not global remote/account atomicity.
func (f *filesAPI) preparedRenditionResult(ctx context.Context, journal *migrationintent.Store,
	e *migrationintent.Rendition) (space.MigrationRenditionReceipt, error) {
	var spec migrationintent.RenditionSpec
	if json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil {
		return space.MigrationRenditionReceipt{}, migrationintent.ErrCorrupt
	}
	if err := f.renditionOriginalLocalReady(ctx, journal, e.Binding, spec); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	stage, outcome, err := f.s.store.MigrationRenditionState(ctx, journal, e, false)
	if err != nil || outcome != "committed" {
		return renditionReceipt(e, stage, outcome), err
	}
	localComplete := e.Staged == nil
	if e.Staged != nil {
		if f.s.parent.files == nil {
			return space.MigrationRenditionReceipt{}, errors.New("prepared rendition: files not configured")
		}
		localComplete, err = f.s.parent.files.MigrationFileAdopted(ctx, f.s.id, e.RecordIDs[0], *e.Staged)
		if err != nil {
			return space.MigrationRenditionReceipt{}, err
		}
		// As in the original full-file path, a not-yet-committed file never
		// enters local adoption lookup. Re-observe after this local read.
		stage, outcome, err = f.s.store.MigrationRenditionState(ctx, journal, e, false)
		if err != nil {
			return renditionReceipt(e, stage, outcome), err
		}
	}
	if localComplete && outcome == "committed" {
		stage = "complete"
	}
	return renditionReceipt(e, stage, outcome), ctx.Err()
}

type renditionInputReader struct {
	context context.Context
	reader  io.Reader
}

func (r renditionInputReader) Read(p []byte) (int, error) {
	if err := r.context.Err(); err != nil {
		return 0, err
	}
	n, err := r.reader.Read(p)
	if cancelled := r.context.Err(); cancelled != nil {
		return n, cancelled
	}
	return n, err
}

func (f *filesAPI) PrepareMigrationRendition(ctx context.Context, input space.MigrationInput,
	requested space.MigrationRenditionSpec, body io.Reader) (space.MigrationRenditionReceipt, error) {
	spec := nativeRenditionSpec(requested)
	if err := spec.Validate(); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if input.Contract != migrationintent.Contract || input.SpecSHA256 != migrationintent.Digest(input.SourceSpec) {
		return space.MigrationRenditionReceipt{}, migrationintent.ErrScope
	}
	if spec.Size >= payloads.InlineMaxSize && f.s.parent.files == nil {
		return space.MigrationRenditionReceipt{}, errors.New("prepared rendition: files not configured")
	}
	if err := f.s.writeGate(ctx); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if err := f.s.store.CheckMigrationWriter(ctx); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	unlock := f.s.store.LockMigration()
	defer unlock()
	journal, err := f.s.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	id := journal.Identity()
	binding := migrationintent.Binding{StoreID: input.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID,
		PlanID: input.PlanID, PlanSHA256: input.PlanSHA256, IntentID: input.IntentID, SourceKey: input.SourceKey}
	nativeSpec, err := json.Marshal(spec)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	fp, err := journal.RenditionFingerprint(binding, nativeSpec, input.SourceSpec)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	// A lost prepare ACK reconciles the exact old intent without reading the
	// caller's body or regenerating a key, signed change or native record ID.
	if old, err := journal.LoadRendition(ctx, input.IntentID); err == nil {
		if old.Binding != binding || old.Fingerprint != fp {
			return space.MigrationRenditionReceipt{}, migrationintent.ErrCollision
		}
		return f.preparedRenditionResult(ctx, journal, old)
	} else if !errors.Is(err, migrationintent.ErrNotFound) {
		return space.MigrationRenditionReceipt{}, err
	}
	if err = f.renditionOriginalLocalReady(ctx, journal, binding, spec); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if err = f.s.store.CheckMigrationRenditionAdmission(ctx, journal, binding, spec); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if body == nil {
		return space.MigrationRenditionReceipt{}, migrationintent.ErrFileContent
	}
	draft, err := journal.ReserveRenditionDraft(ctx, migrationintent.Prepared{Binding: binding, Fingerprint: fp,
		Spec: nativeSpec, SourceSpec: slices.Clone(input.SourceSpec), SpecSHA256: input.SpecSHA256})
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	e := &migrationintent.Rendition{Prepared: draft.Prepared}
	e.Stage = "file-rendition"
	if spec.Size < payloads.InlineMaxSize {
		e.InlineContent, err = io.ReadAll(io.LimitReader(renditionInputReader{context: ctx, reader: body}, spec.Size+1))
		if err != nil {
			return space.MigrationRenditionReceipt{}, err
		}
		if int64(len(e.InlineContent)) != spec.Size || migrationintent.Digest(e.InlineContent) != spec.ContentSHA256 {
			return space.MigrationRenditionReceipt{}, migrationintent.ErrFileContent
		}
	} else {
		staged, err := f.s.parent.files.StageReservedMigrationFile(ctx, f.s.id, binding.IntentID, fp,
			spec.Size, spec.ContentSHA256, renditionInputReader{context: ctx, reader: body}, draft.Key)
		if err != nil {
			return space.MigrationRenditionReceipt{}, err
		}
		e.Staged = &staged
	}
	if err = ctx.Err(); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	// Both local original and native original/tag gates are repeated after
	// streaming. A changed source owner cannot gain an effect from the body.
	if err = f.renditionOriginalLocalReady(ctx, journal, binding, spec); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	e, err = f.s.store.PrepareMigrationRendition(ctx, journal, e, spec)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	return f.preparedRenditionResult(ctx, journal, e)
}

func (f *filesAPI) MigrationRenditionStatus(ctx context.Context, intentID string) (space.MigrationRenditionReceipt, error) {
	if err := f.s.writeGate(ctx); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	unlock := f.s.store.LockMigration()
	defer unlock()
	journal, err := f.s.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	e, err := journal.LoadRendition(ctx, intentID)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	return f.preparedRenditionResult(ctx, journal, e)
}

func (f *filesAPI) CommitMigrationRendition(ctx context.Context, input space.MigrationCommit) (space.MigrationRenditionReceipt, error) {
	if err := f.s.writeGate(ctx); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	unlock := f.s.store.LockMigration()
	var publication *space.FileStatus
	defer func() {
		unlock()
		if publication != nil {
			f.s.parent.fileStatusSubs.dispatch(f.s.id, *publication)
		}
	}()
	journal, err := f.s.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	e, err := journal.LoadRendition(ctx, input.IntentID)
	if err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if input.Contract != migrationintent.Contract || input.StoreID != e.Binding.StoreID ||
		input.PlanID != e.Binding.PlanID || input.PlanSHA256 != e.Binding.PlanSHA256 || input.Fingerprint != e.Fingerprint {
		return space.MigrationRenditionReceipt{}, migrationintent.ErrCollision
	}
	previous, err := f.preparedRenditionResult(ctx, journal, e)
	if err != nil {
		return previous, err
	}
	if previous.Outcome != "prepared" && previous.Outcome != "committed" {
		return previous, nil
	}
	if err = journal.EnsureDurable(ctx); err != nil {
		return space.MigrationRenditionReceipt{}, err
	}
	if e.Staged != nil {
		if f.s.parent.files == nil {
			return space.MigrationRenditionReceipt{}, errors.New("prepared rendition: files not configured")
		}
		if err = f.s.parent.files.VerifyMigrationFile(ctx, f.s.id, *e.Staged); err != nil {
			return space.MigrationRenditionReceipt{}, err
		}
	}
	stage, outcome, err := f.s.store.MigrationRenditionState(ctx, journal, e, true)
	if err != nil {
		return renditionReceipt(e, stage, outcome), err
	}
	if outcome == "committed" && e.Staged != nil {
		err = f.s.store.AdoptMigrationRendition(ctx, journal, e, func() error {
			return f.s.parent.files.AdoptMigrationFile(ctx, f.s.id, e.OwnerObjectID, e.RecordIDs[0], *e.Staged)
		})
		if err != nil {
			return renditionReceipt(e, stage, outcome), err
		}
	}
	result, err := f.preparedRenditionResult(ctx, journal, e)
	if err == nil && e.Staged == nil && previous.Outcome != "committed" &&
		result.Outcome == "committed" && result.LocalFileComplete {
		publication = &space.FileStatus{FileId: e.RecordIDs[0], ObjectId: e.OwnerObjectID,
			State: space.FileStateDurable, Cached: true}
	}
	return result, err
}
