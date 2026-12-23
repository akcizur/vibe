# VIBE

A lightweight, stream-first music library and player. Static Web/PWA frontend with an optional FastAPI + yt-dlp resolver.

## Features
- Local music library stored in IndexedDB.
- Import/export portable JSON backups.
- Search artists, releases/albums, and recordings through MusicBrainz.
- Release artwork through Cover Art Archive.
- Album detail with tracklists and release identifiers.
- Favorites, playlists, playback history, and metadata editing.
- Optional backend for MusicBrainz proxying and yt-dlp search/stream resolution.
- Responsive dark interface; keyboard-accessible controls.

## Run the web app
Serve the repository root with any static HTTP server. For example:

```bash
python -m http.server 8080
```

Open http://localhost:8080.

## GitHub Pages
The repository includes an Actions deployment workflow. Enable Pages once in **Settings → Pages → Build and deployment → Source: GitHub Actions**. The workflow then publishes the static frontend on pushes to `main`. The optional Python backend is not hosted by GitHub Pages and must run separately.

## Optional backend
Python 3.11+ recommended.

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 127.0.0.1 --port 8787
```

Set the API endpoint in VIBE Settings to `http://127.0.0.1:8787`. Install yt-dlp to enable online search and stream resolution. External source availability and playback restrictions vary.

## Data and privacy
The personal library is stored locally in the browser's IndexedDB. Export JSON regularly to create a backup. MusicBrainz and Cover Art Archive are public metadata/artwork services; metadata availability does not grant audio or artwork redistribution rights. MusicBrainz requests are throttled to one request per second and identify this app with a User-Agent from the backend.

## Project structure
- `index.html`, `styles.css`, `app.js`: frontend
- `manifest.webmanifest`, `sw.js`: PWA
- `backend/main.py`: optional metadata and yt-dlp API
- `backend/requirements.txt`: backend dependencies

## Development checks
Run `python -m pytest` in `backend`. Browser playback against external providers must be tested on the target device/browser; mocked tests cannot establish provider availability.
