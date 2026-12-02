# Strict fixture deployment export R2 — public evidence appendix

This appendix follows the immutable original readiness packet at 172e977bdf08adfcfa0cffb9fdb04b0e4d19c610. That packet's Stage 1/2 receipts, read-only audit and first live-fixture decoder failure remain unchanged.

The separately reviewed source correction is d698e76d4b3091a07349b267aee9a98ff362e398, based directly on original controller1aca. It is carried as its own publication ref and is not merged or cherry-picked into this evidence branch or the operational checkout.

The original full deployment receipt remains SHA-256 68a0f02ca68af6dae83eba5ad24e922803df0c0a72bd82c91b2a9b056569c01a. The pure external export produces the original fixture's exact 14 top-level and 6 per-node fields, preserving every admitted value. The corrected public receipt is 105e584692dc7df9828ec3e2f01a3e0b80eb660528d5f9afbbc0ed1364de1dd4. No field or runtime identity was inferred, refreshed, or fabricated by the evidence packaging.

The actual export receipt records zero service starts, SDK starts, helper invocations, confapply invocations, network calls and test invocations. All six existing processes, 17 private inputs, the original runtime bytes and strict decoder remain unchanged. This appendix contains only deployment.json and export-receipt.json; it omits client YAML, fixture-input environment, private configurations, keys, credentials, databases and process environments.

Root separately dispatched the unchanged compiled fixture with corrected input. This appendix does not claim or qualify that subsequent result. The earlier R1 deployment-receipt-decode failure remains an actual retained failure before SDK/native setup.
