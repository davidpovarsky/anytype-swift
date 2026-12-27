# Ktavim code rename

Use Python 3.10+ and Git. Run from the repository root after the feature branches merge. Point `tree` at a **clean, disposable checkout** of the newer commit. Keep this toolkit outside it unless already tracked. The default root is the repository containing these scripts.

```sh
d=Scripts/ktavim-rename
tree=/absolute/path/to/clean/checkout
out="$PWD/.reports/ktavim-$(git -C "$tree" rev-parse --short HEAD)"
mkdir -p "$out"
python3 -m unittest discover -s "$d"
python3 "$d/rename.py" --root "$tree" --check
python3 "$d/check_tree.py" --root "$tree" --base --source-only
python3 "$d/verify_protected.py" --root "$tree" --capture "$out/before.json"
python3 "$d/dependents.py" --root "$tree" --out "$out"
```

Stop on any error. An unknown literal stays unchanged and blocks application. Find its writer and readers, including Linux, native middleware, tests and the shared SDK. For stored or uncertain values add an exact `literal` rule in `protected.json` with its category, reason and source. Use anchored patterns only for a defined namespace. For a proven code reference add a narrow positive rule and a test. Repeat the checks. Capture refuses to overwrite a snapshot.

```sh
python3 "$d/rename.py" --root "$tree" --apply
python3 "$d/rename.py" --root "$tree" --apply
python3 "$d/verify_protected.py" --root "$tree" --snapshot "$out/before.json"
python3 "$d/check_tree.py" --root "$tree" --source-only
python3 "$d/check_tree.py" --root "$tree"
git -C "$tree" diff HEAD --stat
```

Git stages moves. Text and link edits remain in the working tree. A digest in the checkout's Git directory recognizes an unchanged second run. The bundled snapshot covers only `583383ebac39d8b9ebc8618ceddaaa39aa76a528`.

The source check reports uninstalled binaries, environment paths and component harnesses separately. Strict mode exits nonzero for unresolved prerequisites. Imports of known SDK and third-party modules are checked against declared names. Static checks cover generated Loc references, catalogs and recognizable table calls. Dynamic keys, external products, implicit error domains and runtime behavior still need Apple validation.

Review [the compatibility notes](path-dependents.md) before integrating. The TSV lists workflows and scripts first. Read the remaining paths with `gzip -dc Scripts/ktavim-rename/path-dependents-data.tsv.gz`. Each row groups the line numbers for one file and reference. Historical records are for review only.

## What the checks cover

The renamer uses only Python's standard library, Git and `protected.json`. Swift classification uses the enclosing calls, argument labels and bindings. An accessibility spelling cannot authorize a dictionary key. Unresolved protocol inheritance on a candidate property blocks the plan. The scanner follows local aliases, refinements and extensions across files. It cannot type-check imported modules, dynamically constructed values or macros. Preserve comments verbatim, including folder and property names. Stage 1 names stay fixed. See [the reviewed exceptions and integration steps](path-dependents.md).

The verifier reads **all** in-scope Swift literal fragments from the clean base in order, including unbranded and interpolated strings. It checks delimiter digests, non-Swift file bytes, both directions of per-file protected counts and derived keys. It fails on classification errors. The separate `allowed-changes.json` never feeds the renamer. Each row contains the exact context, old value and approved replacement. `<VALUE>` marks one fragment on the current line, following the preceding stripped line. `<LINE>` allows one exact project or catalog line replacement. Each row may be consumed once per capture. File and line order bind the approvals to the captured occurrences.

On a new base review every unmatched change, including harmless context drift. Check both sides of each producer and consumer. Edit the relevant rows by hand, capture to a fresh path and repeat verification. Never generate approvals from the proposed edit or recapture a changed tree. Keep pinned PDF inputs and the external Hanlin selector check open through integration.

## Recovery after interruption

Run only in a disposable checkout. Save its SHA before applying. The moves use a temporary Git index and publish the staged paths together. Interruptions can leave unstaged moves, missing paths or partial text and link edits. A dirty retry is refused. Leave that checkout intact. From the original repository, inspect and preserve its state, then start a separate clean checkout at the recorded SHA.

```sh
git -C "$tree" status --short --untracked-files=all
git -C "$tree" diff HEAD --binary > "$out/interrupted.patch"
base=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["commit"])' "$out/before.json")
git worktree add --detach "$tree-retry" "$base"
tree="$tree-retry"
```

The patch omits untracked files. Retain the interrupted tree until its contents have been reviewed. Repeat the checks in the fresh checkout with a new output directory. No automatic reset, cleanup or rollback runs.
