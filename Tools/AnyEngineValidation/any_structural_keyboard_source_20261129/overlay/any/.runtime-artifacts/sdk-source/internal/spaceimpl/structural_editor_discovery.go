package spaceimpl

import (
	"context"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorDiscoveryService = (*objectService)(nil)

func (o *objectService) DiscoverStructuralEditor(ctx context.Context,request space.StructuralEditorDiscoveryRequest) (
	*space.StructuralEditorDiscovery,error) {
	if request.Contract!=space.StructuralEditorDiscoveryContract { return nil,space.ErrStructuralEditorProtocol }
	if err:=o.structuralEditorOwner(ctx,space.StructuralEditorServiceContract);err!=nil { return nil,err }
	value,err:=o.parent.store.DiscoverStructuralEditorSource(ctx,request.ObjectID)
	if err!=nil { return nil,err }
	if value==nil || value.Discovery==nil || !value.CurrentStoreWriterCheckedAtCapture ||
		value.CurrentWriterLeaseGranted || value.Binding.OperationID!="" { return nil,space.ErrStructuralEditorUnavailable }
	discovered:=value.Discovery
	out:=&space.StructuralEditorDiscovery{
		Contract:space.StructuralEditorDiscoveryContract,
		Binding:structuralActivationBindingOut(value.Binding),
		EpochAbsent:discovered.EpochAbsent,HistorySHA256:discovered.HistorySHA256,
		NativeFrontier:append([]string(nil),discovered.NativeFrontier...),
		CurrentSignedFrontierVerified:discovered.CurrentSignedFrontierVerified,
		CurrentStoreWriterCheckedAtCapture:true,CurrentWriterLeaseGranted:false,
	}
	if discovered.Read!=nil {
		out.Read,err=structuralEditorReadOut(discovered.Read,request.ObjectID,discovered.Read.EpochCID)
		if err!=nil { return nil,err }
	}
	if out.EpochAbsent!=(out.Read==nil) { return nil,space.ErrStructuralEditorUnavailable }
	return out,nil
}
