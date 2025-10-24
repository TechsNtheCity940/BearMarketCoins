Mobile PWA / Native client notes

We're planning a mobile-first PWA for camera-first coin capture and quick annotation.

Minimal PWA scaffold (client-agnostic):
- `static/pwa/manifest.json` — web manifest
- `static/pwa/sw.js` — service worker for offline capture & caching
- `templates/capture.html` — simple capture UI that posts images to `/upload`

Next steps:
- I can add a small React PWA or a plain HTML/JS PWA scaffold with camera capture, upload, and local annotation overlay.
- If you'd like a native app, I can scaffold a React Native app with a camera screen and sync to the Flask backend.
