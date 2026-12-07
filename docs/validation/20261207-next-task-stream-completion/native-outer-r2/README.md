# Original TaskStream baseline: mutable lease phase reader correction

This is a source-only successor. No TaskStream launcher, Mac control stage, resolver or native test has been invoked. The earlier allocation af9f0e43 and launch2ae26bc2 at public67c16ec2 were withdrawn before dispatch and remain immutable in native-outer-r1.

The unchanged original controller785cb6 initializes lease.phase with the attempt. Every actual command launched after that lease exists appends its {phase: child label, pid, pgid} to owned_children, then updates lease.phase to that label. close_phase retains the label. Two admission commands run before lease creation, so they exist in the command receipt but not in owned_children.

The R2 remote reader and independent snapshot now require the lease owned_children list to equal the exact suffix of actual launched command identities in the bound receipt. The raw phase must equal the last such child label; it may equal the initial attempt only when owned_children is empty. Attempt identity remains bound through the immutable receipt, exact receipt directory and lease filename, agent/conversation/run, source, controller/spec and allocation. Every prior terminal state, closure, retired-child and success-domain predicate remains intact.

Only reconcile changes in the supervisor; its other11 functions are byte-exact. All five snapshot functions are unchanged. The launcher changes only its GCP source directory and the two derived reader SHA constants; all18 functions are byte-exact. Bootstrap, cancellation reader, native spec, original package, source, thirteen fixtures, capacity thresholds and deadlines are unchanged. Complete reversals restore all three original source files.

The current source tuple is remote7df72edb, snapshot466ff5ba, launcherec14d51b, bootstrapa473ac64, native controller785cb6 and specf0911ed7. The proposed attempt remains baseline-r1-20261207-0400: this is an identifier, not an actual start. New allocation and launch templates are unbound and unauthorized. A distinct Root review/allocation must precede the single baseline invocation. Candidate and retry remain unallocated.

The PDF bounded finding is preserved as peer-schema-finding-r1.json. It is a source finding, not a runtime failure or test result.
