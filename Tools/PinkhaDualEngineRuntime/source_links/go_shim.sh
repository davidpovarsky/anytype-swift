#!/bin/bash
# gomobile compiles a generated module "gobind". Alone it would resolve its own
# dependency versions. Here it joins the workspace of the four source modules,
# so the framework is compiled with the versions that the source names.
set -euo pipefail
if [ -f go.mod ] && head -1 go.mod | grep -qx 'module gobind'; then
  if [ "${1:-} ${2:-}" = "mod tidy" ]; then
    printf 'module gobind\n\ngo 1.27.4\n\nrequire golang.org/x/mobile %s\n' "$SOURCE_LINKS_MOBILE" > go.mod
    { sed '/^)$/d' "$SOURCE_LINKS_WORKSPACE/go.work"; printf '\t%s\n)\n' "$PWD"; } > gobind.work
    cp "$SOURCE_LINKS_WORKSPACE/go.work.sum" gobind.work.sum
    exit 0
  fi
  export GOWORK="$PWD/gobind.work"
fi
exec "$SOURCE_LINKS_GO" "$@"
