# Notes for Claude

## 「使用skill」/「使用之前的方法」
- When the user replies 「使用skill」 or 「使用之前的方法」 after sending a Threads or Instagram link, re-run the **threads-ig-extract** skill on that link (not itinerary-publish).
  - Run the text step (social_text.js) on the cleaned URL (strip `?…` / `#…` from IG links).
  - Then run the image step (social_images.js) once, even if the text step hit a login wall.
  - Only large images (about 900px wide or more) belong to the post. Images around 360–640px are thumbnails of other posts.
  - If both steps are walled or truncated, it is fine to use another route (e.g. a third-party scraper service such as Apify, with the user's own API key) or ask the user for screenshots.
- 「使用skill 讀<url>」 means the same thing, applied to that URL.

## Instagram carousel posts: read every slide
- For an IG carousel (`/p/<code>`), don't stop at the 1–2 slides `social_images.js` returns. Run:
  `PW=$(npm root -g)/playwright NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt node tools/ig_carousel.cjs "<url>" <outDir>`
  - It opens the post logged out.
  - It clicks the Next arrow slide by slide and saves each slide as `slideNN.jpg`.
  - It ends with `STOP=end`, `STOP=login_wall@N` or `STOP=rate_limited`.
- Look at every slide in order:
  - Label photo slides 「照片」.
  - Copy text slides word for word in the original language, numbered 第 N 張.
  - Translate to Traditional Chinese only after the full transcription.
- If it stops at a login wall, tell the user which slide it stopped on and don't guess the rest.
  - On `rate_limited`, wait a few minutes and run once more.
- Never like, comment, follow or save.
- The same steps were added to the synced threads-ig-extract skill. That copy may be overwritten by a plugin sync; this section and `tools/ig_carousel.cjs` are the durable copy.
