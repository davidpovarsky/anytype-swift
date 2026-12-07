# Original TaskStream isolated control refusal

Actual job `job_c1844f723e9f` returned 75 before resolver or native invocation. No method ran. Controller 92d15a72 used two physical lease filenames as logical manifest keys instead of the accepted `original-leases/inner.json` and `original-leases/supervisor.json`; the physical paths were already correct. A read-only independent comparison proved all 277 original nodes, bytes, stable native metadata and archive 31fd unchanged.

The new workspace and native lease are lstat-absent. The raw receipt also preserves `KeyError('original-package')` from postflight indexing an absent package root; it is not evidence of native custody. The actual supervisor and controller closed, its supervisor lease is finished, and all three locks are free. The first independent observer's `exit` versus actual supervisor `exit_code` premise and failed transport remain preserved.

Complete control-only custody: 54 Mac control/lease nodes, 1,880,202 file bytes; all GCP launch/controller/raw transport and prior failure history are included in the 165-member archive bound by the adjacent proof. Every member was read back. The full manifest and 4,389,570-byte archive are retained at the absolute GCP paths in that proof. This is a complete capture of the actual control scope; no new package, dependency checkout or test product is claimed.

Original baseline 808c5075 and candidate 9814137d, all 13 fixture methods, original package files and dependency pins remain unchanged. No native or resolver replay occurred during diagnosis/custody. Native allocation release requires the separate Root disposition; this proof does not authorize retry, cache reuse, restoration or deletion.
