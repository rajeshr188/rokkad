#!/usr/bin/env bash
set -euo pipefail

if (( $# < 4 )) || [[ $1 != --dry-run && $1 != --apply ]]; then
    echo "Usage: $0 --dry-run|--apply LIVE_IMAGE_ID ROLLBACK_IMAGE_ID [STAGED_IMAGE_ID via ROKKAD_STAGED_IMAGE] EXPIRED_IMAGE_ID..." >&2
    exit 2
fi
mode=$1
live=$2
rollback=$3
staged=${ROKKAD_STAGED_IMAGE:-}
shift 3

for id in "$live" "$rollback" "${staged:-$live}" "$@"; do
    [[ $id =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "Use exact image IDs" >&2; exit 2; }
done
docker image inspect --format '{{.Id}}' "$live" "$rollback" "${staged:-$live}" >/dev/null
inventory=$(docker image ls --all --no-trunc --format '{{.ID}}')
for id in "$@"; do
    if [[ $id == "$live" || $id == "$rollback" || $id == "$staged" ]]; then
        echo "Protected release image: $id"
        continue
    fi
    if ! grep -Fxq -- "$id" <<< "$inventory"; then
        echo "Image already absent: $id"
        continue
    fi
    references=$(docker container ls --all --quiet --filter "ancestor=$id")
    if [[ -n $references ]]; then
        echo "Image referenced by a container: $id"
        continue
    fi
    if [[ $mode == --dry-run ]]; then
        echo "Would request removal: $id"
    else
        docker image rm --no-prune "$id"
    fi
done
