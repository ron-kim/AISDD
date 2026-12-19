#!/usr/bin/env bash
# Read an Instagram Reel's video content without logging in.
# Usage: bash tools/ig_reel_frames.sh "<reel url>" <outDir> [secondsPerFrame=2]
# 1) yt-dlp downloads the public reel (logged out, no cookies) + info json (caption, uploader, date).
# 2) On HTTP 429 it waits 3 minutes and retries ONCE, then stops (STOP=rate_limited).
# 3) ffmpeg grabs one frame every N seconds and tiles them 4x2 into grid01.jpg, grid02.jpg …
#    so on-screen captions / prices / times can be read in order.
# Never likes, comments, follows or saves anything.
set -u
URL="${1:?reel url}"; OUT="${2:?out dir}"; STEP="${3:-2}"
URL="${URL%%\?*}"; URL="${URL%%#*}"
mkdir -p "$OUT" && cd "$OUT" || exit 1
export SSL_CERT_FILE="${SSL_CERT_FILE:-/root/.ccr/ca-bundle.crt}" REQUESTS_CA_BUNDLE="${REQUESTS_CA_BUNDLE:-/root/.ccr/ca-bundle.crt}"
command -v yt-dlp >/dev/null || pip install -q -U yt-dlp
dl(){ yt-dlp --no-progress --no-cookies -o "v.%(ext)s" --merge-output-format mp4 --write-info-json "$URL" 2>&1 | tail -4; }
LOG=$(dl); echo "$LOG"
if [ ! -f v.mp4 ]; then
  if echo "$LOG" | grep -q "429"; then echo "rate limited, waiting 180s then one retry"; sleep 180; LOG=$(dl); echo "$LOG"; fi
fi
if [ ! -f v.mp4 ]; then
  if echo "$LOG" | grep -qi "login\|private"; then echo "STOP=login_wall"; elif echo "$LOG" | grep -q "429"; then echo "STOP=rate_limited"; else echo "STOP=error"; fi
  exit 2
fi
python3 - <<'PY'
import json
d=json.load(open('v.info.json'))
print('UPLOADER',d.get('channel') or d.get('uploader'),'| DATE',d.get('upload_date'),'| DURATION',d.get('duration'))
print('CAPTION',d.get('description') or '')
PY
rm -f grid*.jpg
ffmpeg -loglevel error -i v.mp4 -vf "fps=1/${STEP},scale=360:-1,tile=4x2" -q:v 4 grid%02d.jpg
ls grid*.jpg | sed 's/^/GRID /'
echo "STOP=end"
