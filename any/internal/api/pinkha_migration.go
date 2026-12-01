package api

// SpecBase64 carries a bounded ordinary JSON source specification. It never
// carries signed native envelopes or caller-selected object/block IDs.
type MigrationPrepareRequest struct {
	Contract   string `json:"contract"`
	StoreID    string `json:"storeId"`
	PlanID     string `json:"planId"`
	PlanSHA256 string `json:"planSHA256"`
	SourceKey  string `json:"sourceKey"`
	SpecBase64 string `json:"specBase64"`
	SpecSHA256 string `json:"specSHA256"`
}

type MigrationObjectSpec struct {
	Type              string                    `json:"type"`
	Collections       []string                  `json:"collections,omitempty"`
	InitialProperties map[string]map[string]any `json:"initialProperties,omitempty"`
}

type MigrationBlockSpec struct {
	ObjectID string         `json:"objectId"`
	Dataset  string         `json:"dataset"`
	Type     string         `json:"type"`
	Style    map[string]any `json:"style,omitempty"`
	Text     string         `json:"text"`
	Nav      BlockNav       `json:"nav"`
}
