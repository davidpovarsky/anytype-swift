package api

import "encoding/json"

type PinkhaOperationReadReadiness struct {
	Version    int    `json:"version"`
	State      string `json:"state"`
	Generation string `json:"generation"`
}

type PinkhaOperationReadVariant struct {
	Record         json.RawMessage `json:"record"`
	CanonicalBytes []byte          `json:"canonicalBytes"`
	Reachability   string          `json:"reachability"`
}

type PinkhaOperationRead struct {
	Contract     string                       `json:"contract"`
	ReadContract string                       `json:"readContract"`
	Version      int                          `json:"version"`
	Scope        string                       `json:"scope"`
	SpaceID      string                       `json:"spaceId"`
	RootObjectID string                       `json:"rootObjectId"`
	Dataset      string                       `json:"dataset"`
	OperationID  string                       `json:"operationId"`
	Complete     bool                         `json:"complete"`
	Outcome      string                       `json:"outcome"`
	Variants     []PinkhaOperationReadVariant `json:"variants"`
	Readiness    PinkhaOperationReadReadiness `json:"readiness"`
}
