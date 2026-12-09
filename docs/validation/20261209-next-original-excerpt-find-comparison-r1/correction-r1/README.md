# Exact fixture argument-order correction

The initial product `e4c561beab94db9a69c2b56c0d721509f95684ae` and its documentation child `0391e25af128179174b4e2b0391e2b5ae9ba99c8` remain preserved as **SOURCE_BLOCKED** history. Independent source review found that one new Core fixture call supplied `text:` before `edition:`, although the original helper declares `edition:` before `text:`.

The exact normal successor is `433f643cb4faae136715cdba4b56ab93e83e38e9`, tree `20add0b62991841b5d230db1def2e3370362a079`, sole parent `0391e25af128179174b4e2b0391e2b5ae9ba99c8`. Root explicitly continued the existing four-file grant for this argument-order correction only.

The corrected fixture is 25,410 bytes with SHA256 `6866749c4738d2e704dd98b0014fe762f01fb8122b4932aa1ed6cf13071420fc`. The complete before/after bodies and exact single operation are retained in the inverse. All other fixture bytes, all assertions, 16 Core methods, 16 App methods, the original ten methods, both production files and the App fixture are unchanged. No old file or report was overwritten.

The fixed full readback verifies all four current Swift bodies (115,602 bytes) and all seven affected canonical tree vectors. Use `SOURCE_REVIEW_ENTRY_R2.json` for the current tuple; the earlier entry intentionally describes the blocked original tuple.

This is a source correction and immutable Git verification. No Swift compiler, Core/App test, Native, mounted UI, provider, RTL/device or performance execution occurred. Independent correction disposition is separate; runtime acceptance remains NOT_RUN.
