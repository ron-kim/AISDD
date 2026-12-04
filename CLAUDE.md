# Notes for Claude

## 「使用skill」/「使用之前的方法」
- When the user replies 「使用skill」 or 「使用之前的方法」 after sending a Threads or Instagram link, re-run the **threads-ig-extract** skill on that link (not itinerary-publish).
  - Run the text step (social_text.js) on the cleaned URL (strip `?…` / `#…` from IG links).
  - Then run the image step (social_images.js) once, even if the text step hit a login wall.
  - Only large images (about 900px wide or more) belong to the post. Images around 360–640px are thumbnails of other posts.
  - If both steps are walled or truncated, it is fine to use another route (e.g. a third-party scraper service such as Apify, with the user's own API key) or ask the user for screenshots. Never log in to Threads or Instagram.
- 「使用skill 讀<url>」 means the same thing, applied to that URL.
