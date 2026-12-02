package crdt

// StructuralProjectionDigest runs the ORIGINAL complete batch encoding/bounds.
// It is comparison DATA only: no storage, publication or native authority is
// obtained from a caller's batch or digest. Signed history owners use it to
// reproduce a captured causal-prefix digest without publishing that prefix.
func StructuralProjectionDigest(batch StructuralProjectionBatch) (string, error) {
	head, _, err := prepareStructuralProjection(batch)
	if err != nil {
		return "", err
	}
	return head.SHA256, nil
}
