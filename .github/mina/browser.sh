#!/usr/bin/env bash
# Keep checkout, GitHub credentials and deployment actions on the runner.
set -euo pipefail
: "${MINA_PW_IMAGE:?missing pinned browser environment}"
test -d dist
mkdir -p qa
opts=(--rm --init --pull=never --shm-size=1g --cap-drop=ALL --security-opt=no-new-privileges
      --user "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/deps
      -e TZ -e PYTHONHASHSEED -e BASE_PATH -e SITE_ORIGIN
      -v "$RUNNER_TEMP/pwdeps:/deps:ro" -v "$PWD/scripts:/work/scripts:ro"
      -v "$PWD/qa:/work/qa" -v "$PWD/official_listening.json:/work/official_listening.json:ro"
      -v "$PWD/one_note_samba.json:/work/one_note_samba.json:ro" -w /work)
mode=$1
shift
case "$mode" in
  render) opts+=(-v "$PWD/dist:/work/dist") ;; # Google Fonts and local HTTP previews
  verify) opts+=(-v "$PWD/dist:/work/dist:ro") ;;
  *) exit 1 ;;
esac
if [[ $# == 1 && -f "$1" ]]; then
  # Preserve the exact Actions run block and propagate a failed command.
  opts+=(-v "$1:/step.sh:ro")
  set -- bash -eo pipefail -c 'function python { python3 "$@"; }; source /step.sh'
else
  [[ "$mode" == render && "$1" == python && "$2" == scripts/render_social_cards.py ]]
  shift
  set -- python3 "$@"
fi
exec docker run "${opts[@]}" "$MINA_PW_IMAGE" "$@"
