# Media outer: corrected existing Ubuntu Mac2 route

Status: SOURCE ONLY; no source stage, generator, compiler, simulator or runtime test was dispatched.

Use `gcp_launcher_ubuntu_r2.py` with `launch-spec-ubuntu-r2-template.json` and `outer-source-plan-ubuntu-r2.json` after the required actual source freeze and Root allocation. The prior1aa9 launcher, template, plan and README remain immutable history.

The sole executable change is the local sudo user in `ssh_argv`: `d_povarsky` becomes `ubuntu`. The earlier evidence bound a d_povarsky Mac1 transport; it did not establish that user's Mac2 alias. That mistaken inference was caught during Root source review before any Media outer execution.

The corrected route is independently bound to the retained actual source-study ownership read: transport d175edbdbeb3e021b62c19c14cb4b33d693b0cec44852d25e6ce9694959b95f0 ran `sudo -n -u ubuntu -H ssh` with BatchMode and StrictHostKeyChecking enabled to `scaleway-mac-2`. It returned actual hostname `b9c3396a-d75c-4700-870e-9cb7387c97ae`, UID501 and exit0; the actual SSH PID/group1639845 were reaped and absent. The stdout b4d68574 and source99d90e83 are bound through the Root-indexed union c6728049. `existing-ubuntu-mac2-route-binding.json` contains the exact source/receipt chain.

No SSH config, identity, host key, account or credential was created or changed. No new remote connection was made to prepare this correction, and no key bytes were read or printed. All original HQ11/App/SDK/Heart ownership remains held.

The exact single replacement reverses the entire corrected launcher to318a4725. The other17 launcher functions, both embedded readers, remote supervisor0fdc9f5d, inner controller80c599, generator14b483 and original whole product plus14 fixtures remain unchanged. Deadlines, cancellation, actual PID authority, closure, source/capacity/device gates and output custody remain unchanged. Templates are deliberately UNBOUND and UNALLOCATED. The original outer lifecycle peer review a24325a5 is included separately; the route correction awaits Root's final source read.
