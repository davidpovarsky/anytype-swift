package claims

import "github.com/anyproto/any-sync-sdk/handler"

const (
	PropertyPresentationCollection     = "pinkha_presentation_v1"
	PropertyPresentationHiddenProperty = "hiddenProperties"
	PropertyPresentationMaxKeys        = 512
	PropertyPresentationMaxKeyBytes    = 4096
	PropertyPresentationFormat         = "pinkha-property-visibility-v1"
)

// Visibility stores exact opaque presentation keys, never another copy of
// canonical values or derived Torah properties. Hiding preserves those values.
func NewPresentationCollection() handler.Collection {
	return handler.Collection{Id: PropertyPresentationCollection, Name: "Property presentation", Hidden: true, Properties: []handler.PropertyDecl{{Id: PropertyPresentationHiddenProperty, Name: "Hidden properties", Kind: handler.PropertyKindArray, Scope: handler.ScopeSynced, XFormat: map[string]any{"type": PropertyPresentationFormat}}}}
}
