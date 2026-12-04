#!/usr/bin/env bash
# Read a public Instagram post through Instagram's official embed page
# (/p/<code>/embed/captioned/), the page Instagram serves for embedding
# posts on other sites. No login and no cookies.
#
# Usage: bash tools/ig_embed.sh <instagram post URL or shortcode> [output dir]
# Prints the caption and the image URLs. With an output dir, also saves the images there.
set -euo pipefail

arg="${1:?usage: ig_embed.sh <url|shortcode> [outdir]}"
out="${2:-}"

# Extract the shortcode from /p/<code>, /reel/<code> or /reels/<code>, or take a bare shortcode.
code="$(printf '%s' "$arg" | sed -E 's#^.*/(p|reel|reels)/([A-Za-z0-9_-]+).*$#\2#')"
if ! printf '%s' "$code" | grep -Eq '^[A-Za-z0-9_-]{5,40}$'; then
  echo "bad shortcode: $code" >&2; exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
CA=()
[ -f /root/.ccr/ca-bundle.crt ] && CA=(--cacert /root/.ccr/ca-bundle.crt)

status="$(curl -sS "${CA[@]}" -A "$UA" -o "$tmp/embed.html" -w '%{http_code}' \
  "https://www.instagram.com/p/${code}/embed/captioned/")"
echo "EMBED $code HTTP $status"
[ "$status" = "200" ] || exit 2
[ -n "$out" ] && { mkdir -p "$out"; cp "$tmp/embed.html" "$out/embed.html"; }
if grep -q '"pageID":"httpErrorPage"' "$tmp/embed.html"; then
  echo "EMBED_ERROR_PAGE: Instagram served its error page instead of the post (embed disabled or not served here)"
  exit 3
fi

python3 -I - "$tmp/embed.html" "$tmp/urls.txt" <<'PY'
import re, html, sys, json
s = open(sys.argv[1], encoding='utf-8', errors='replace').read()

# Caption shown on the embed page
m = re.search(r'class="Caption"[^>]*>(.*?)<div class="CaptionComments"', s, re.S) \
    or re.search(r'class="Caption"[^>]*>(.*?)</div>', s, re.S)
if m:
    t = re.sub(r'<br\s*/?>', '\n', m.group(1))
    t = re.sub(r'<[^>]+>', '', t)
    print('CAPTION\n' + html.unescape(t).strip())
else:
    print('CAPTION (not found)')

# Image URLs: the visible <img class="EmbeddedMediaImage"> plus any display_url in embedded JSON
urls = []
for u in re.findall(r'class="EmbeddedMediaImage"[^>]*src="([^"]+)"', s):
    urls.append(html.unescape(u))
for u in re.findall(r'"display_url"\s*:\s*"([^"]+)"', s):
    try:
        urls.append(json.loads('"' + u + '"'))
    except Exception:
        urls.append(u.replace('\\/', '/'))
seen = []
for u in urls:
    if u not in seen:
        seen.append(u)
print(f'IMAGES {len(seen)}')
for u in seen:
    print(u)
open(sys.argv[2], 'w').write('\n'.join(seen))
PY

if [ -n "$out" ]; then
  mkdir -p "$out"
  i=0
  while IFS= read -r u; do
    [ -z "$u" ] && continue
    i=$((i+1))
    curl -sS "${CA[@]}" -A "$UA" -o "$out/$i.jpg" "$u" || echo "download failed: $i" >&2
  done < "$tmp/urls.txt"
  echo "saved $i images to $out"
fi
