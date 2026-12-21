#!/bin/bash
# Put a video on a temporary public host and print its direct URL (the preview link, and what Zapier downloads).
#   bash ci/host_upload.sh <file.mp4> [1h|12h|24h|72h]
# litterbox.catbox.moe first (expires by itself, up to 1 GB), then uguu.se (about 3 h). The URL is checked before use.
set -euo pipefail
f="${1:?file}"; ttl="${2:-24h}"
check() { curl -sSIL --max-time 60 "$1" | grep -qiE '^content-type: *video/'; }
for try in 1 2 3; do
  url=$(curl -sS --max-time 600 -F "reqtype=fileupload" -F "time=$ttl" -F "fileToUpload=@$f" \
        https://litterbox.catbox.moe/resources/internals/api.php || true)
  if [[ "$url" == https://* ]] && check "$url"; then echo "$url"; exit 0; fi
  url=$(curl -sS --max-time 600 -F "files[]=@$f" https://uguu.se/upload | python3 -c 'import json,sys; print(json.load(sys.stdin)["files"][0]["url"])' || true)
  if [[ "$url" == https://* ]] && check "$url"; then echo "$url"; exit 0; fi
  echo "temp host upload failed (try $try), retrying..." >&2; sleep $((try * 20))
done
echo "::error::could not put the video on a temporary host" >&2; exit 1
