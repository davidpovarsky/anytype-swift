package spaceobjects

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

type StructuralEditorDiscoverySource struct {
	Binding migrationintent.StructuralActivationBinding
	Discovery *object.StructuralEditorDiscovery
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted bool
}

// Discovery is a separate writer-side capture so it can report the ACTUAL
// Store generation. Existing read-only projection APIs remain unchanged.
func (s *Store) DiscoverStructuralEditorSource(ctx context.Context,objectID string) (
	*StructuralEditorDiscoverySource,error) {
	if ctx==nil || s==nil || !structuralActivationStoreID(objectID) { return nil,ErrStructuralEditorStore }
	unlock:=s.LockMigration();defer unlock()
	journal,err:=s.structuralActivationStoreJournal(ctx)
	if err!=nil { return nil,err }
	identity:=journal.Identity()
	native,err:=s.Get(ctx,objectID)
	if err!=nil { return nil,err }
	if native==nil || native.Id()!=objectID { return nil,ErrStructuralEditorStore }
	discovered,err:=native.DiscoverStructuralEditorProjection(ctx,
		object.DefaultStructuralHistoryLimits(),crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { return nil,err }
	if discovered==nil || discovered.Contract!=object.StructuralEditorDiscoveryContract ||
		discovered.Scope.SpaceID!=s.spaceId || discovered.Scope.ObjectID!=objectID ||
		discovered.Scope.Dataset!="editor_blocks" || !discovered.CurrentSignedFrontierVerified ||
		discovered.CurrentWriterLeaseGranted || !migrationintent.ValidID(discovered.HistorySHA256) ||
		len(discovered.NativeFrontier)==0 || len(discovered.NativeFrontier)>object.DefaultStructuralHistoryLimits().Parents ||
		(discovered.EpochAbsent!=(discovered.Read==nil)) {
		return nil,ErrStructuralEditorStore
	}
	if discovered.Read!=nil && !structuralEditorReadMatches(discovered.Read,s.spaceId,objectID,discovered.Read.EpochCID) {
		return nil,ErrStructuralEditorStore
	}
	if err=s.structuralActivationStoreOwner(ctx);err!=nil { return nil,err }
	return &StructuralEditorDiscoverySource{
		Binding:migrationintent.StructuralActivationBinding{StoreID:identity.StoreID,AccountID:identity.AccountID,
			SpaceID:identity.SpaceID,ObjectID:objectID},
		Discovery:discovered,CurrentStoreWriterCheckedAtCapture:true,CurrentWriterLeaseGranted:false,
	},nil
}
