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

## Instagram Reels: read the video with yt-dlp
- A Reel's caption is often one line; the real content (times, prices, places) is in the on-screen text. Run:
  `bash tools/ig_reel_frames.sh "<reel url>" <outDir> [secondsPerFrame=2]`
  - It downloads the public reel logged out with `yt-dlp` (no cookies) and prints uploader, date and caption.
  - It tiles one frame every N seconds into `gridNN.jpg` (4×2) with ffmpeg.
  - It ends with `STOP=end`, `STOP=rate_limited`, `STOP=login_wall` or `STOP=error`.
- HTTP 429 is common on the first try: the script waits 3 minutes and retries once. If it still says `rate_limited`, wait a few more minutes and run once more; don't loop.
- Look at every grid in order. Copy each frame's on-screen text word for word with its timestamp, then translate to Traditional Chinese.
- Speech is not transcribed (no speech-to-text installed); say so if narration seems to matter.
- Never pass cookies, log in, like, comment, follow or save.
- The same steps were added to the synced threads-ig-extract skill (scripts/ig_reel_frames.sh). That copy may be overwritten by a plugin sync; this section and `tools/ig_reel_frames.sh` are the durable copy.

## Threads posts with a video
- yt-dlp does not support Threads. Run:
  `PW=$(npm root -g)/playwright NODE_EXTRA_CA_CERTS=/root/.ccr/ca-bundle.crt node tools/threads_video_frames.cjs "<post url>" <outDir> [secondsPerFrame=2]`
  - It opens the public post logged out, takes the main post's `<video>` source, downloads it and tiles frames into `gridNN.jpg` (4×2).
  - It ends with `STOP=end`, `STOP=no_video`, `STOP=login_wall` or `STOP=error`.
- Read every grid in order; copy on-screen text word for word with timestamps, then translate to Traditional Chinese. Speech is not transcribed.
- Never like, reply, follow, repost or save.
- Also added to the synced threads-ig-extract skill (scripts/threads_video_frames.cjs); this section and `tools/threads_video_frames.cjs` are the durable copy.
