# VIBE API

Base URL defaults to `http://127.0.0.1:8787`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Backend status and yt-dlp version |
| GET | `/api/music/search?type=artist&q=...` | MusicBrainz artist/release/recording search |
| GET | `/api/music/release/{mbid}` | Release detail with media, tracks, labels, DiscIDs and ISRCs |
| GET | `/api/search?q=...` | yt-dlp online search |
| GET | `/api/resolve?url=...` | Resolve supported provider URL to a direct audio URL |

The backend throttles MusicBrainz calls to approximately one request per second. It sets an identifying User-Agent. Stream resolution accepts HTTPS URLs only from an explicit provider allow-list and rejects non-public DNS results. Do not expose this unauthenticated local service to the public internet.
