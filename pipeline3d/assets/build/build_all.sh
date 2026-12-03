#!/bin/bash
# build_all.sh : rebuild every model in the kit (about 15 minutes in the cloud container; QUICK=1 for a 1-minute rough pass)
set -e
here="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-$HOME/bpyenv/bin/python}"
for a in bus stop person phone reader rail platform_track dog dogbag; do
  "$PY" "$here/$a.py" 2>&1 | grep -E "^\[|Error|Traceback" || true
done
ls -la "$here/../public/kit"
