# Exact proposed TaskStream namespace

| Binding | Exact expected value | Source checks |
|---|---|---|
| attempt | `baseline-r4-20261207-1100` | Explicit control/spec/reader audit |
| work | `/Users/m1/builds/pinkha-next-task-stream-completion-r4-255b921a` | Explicit control/spec/reader audit |
| control | `/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r4` | Explicit control/spec/reader audit |
| phase | `/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/native-r4/evidence/baseline-r4-20261207-1100` | Explicit control/spec/reader audit |
| innerLease | `/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r4-20261207-1100.json` | Explicit control/spec/reader audit |
| supervisorLease | `/Users/m1/.local/state/mac-storage/leases/pinkha-next-task-stream-255b921a-baseline-r4-20261207-1100-supervisor.json` | Explicit control/spec/reader audit |
| cancellation | `/Users/m1/builds/pinkha-next-task-stream-controls-255b921a/baseline-r4-20261207-1100.cancel.json` | Explicit control/spec/reader audit |
| gcpAttempt | `/mnt/development/projects/evidence/pinkha-next-255b921a/task-stream-native-execution/baseline-r4-20261207-1100` | Explicit control/spec/reader audit |

All six executable source files were scanned including top-level literals. Four full-match gates and two direct-equality reader gates accept only the exact proposed attempt. Old R1/R2/R3 paths are confined to immutable prior-failure reads and exact review evidence; none supplies a new output path.

All 36 prospective payload members are fully decoded and equal their physical inputs. The first 31 original inputs remain identical and ordered. One Root O6 disposition is appended. Allocation remains a false, unbound template; actual grant files and the proposed GCP attempt do not exist. This is source proof, not remote absence or an execution grant.
