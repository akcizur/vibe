"""Optional local VIBE API: MusicBrainz proxy and yt-dlp resolver."""
from __future__ import annotations
import ipaddress
import os
import re
import socket
import time
from urllib.parse import urlparse, quote
from typing import Literal
import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

APP_VERSION = "2.3.0"
MB_BASE = "https://musicbrainz.org/ws/2"
USER_AGENT = os.getenv("VIBE_USER_AGENT", "VIBE-Music-Library/2.3.0 (https://github.com/akcizur/vibe)")
ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "music.youtube.com", "youtu.be", "soundcloud.com", "www.soundcloud.com", "bandcamp.com", "www.bandcamp.com", "vimeo.com", "www.vimeo.com", "mixcloud.com", "www.mixcloud.com"}
app = FastAPI(title="VIBE API", version=APP_VERSION)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("VIBE_CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173,http://127.0.0.1:5173,tauri://localhost").split(","), allow_credentials=False, allow_methods=["GET"], allow_headers=["*"])
_last_mb = 0.0

def _musicbrainz_get(path: str):
    global _last_mb
    delay = 1.05 - (time.monotonic() - _last_mb)
    if delay > 0:
        time.sleep(delay)
    _last_mb = time.monotonic()
    with httpx.Client(timeout=15, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}) as client:
        response = client.get(f"{MB_BASE}/{path}", params={"fmt": "json"})
        if response.status_code == 503:
            raise HTTPException(503, "MusicBrainz rate limit or temporary unavailability")
        response.raise_for_status()
        return response.json()

def _validate_source_url(raw: str) -> str:
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.hostname:
        raise HTTPException(400, "Only HTTPS source URLs are accepted")
    host = parsed.hostname.lower().rstrip(".")
    if not any(host == allowed or host.endswith("." + allowed) for allowed in ALLOWED_HOSTS):
        raise HTTPException(400, "This source domain is not supported")
    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        for item in addresses:
            ip = ipaddress.ip_address(item[4][0])
            if not ip.is_global:
                raise HTTPException(400, "Non-public network destinations are blocked")
    except socket.gaierror:
        raise HTTPException(400, "Source host could not be resolved")
    return raw

@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION, "yt_dlp": _yt_version()}

def _yt_version():
    try:
        import yt_dlp
        return yt_dlp.version.__version__
    except Exception:
        return None

@app.get("/api/music/search")
def music_search(type: Literal["artist", "release", "recording"] = "release", q: str = Query(min_length=1, max_length=200), limit: int = Query(20, ge=1, le=50)):
    safe_q = q.replace("\n", " ").strip()
    if not safe_q:
        raise HTTPException(400, "Search query is empty")
    return _musicbrainz_get(f"{type}/?query={quote(safe_q, safe='')}&limit={limit}")

@app.get("/api/music/artist/{mbid}")
def artist_detail(mbid: str):
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", mbid):
        raise HTTPException(400, "Invalid MusicBrainz artist ID")
    return _musicbrainz_get(f"artist/{mbid}?inc=release-groups+aliases+genres+tags+url-rels")

@app.get("/api/music/release/{mbid}")
def release_detail(mbid: str):
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", mbid):
        raise HTTPException(400, "Invalid MusicBrainz release ID")
    return _musicbrainz_get(f"release/{mbid}?inc=recordings+artist-credits+labels+media+discids+isrcs")

@app.get("/api/search")
def online_search(q: str = Query(min_length=1, max_length=200), limit: int = Query(10, ge=1, le=25)):
    try:
        import yt_dlp
    except ImportError:
        raise HTTPException(503, "Install yt-dlp to enable online search")
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True, "default_search": "ytsearch"}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            data = ydl.extract_info(f"ytsearch{limit}:{q}", download=False)
        return {"results": [{"id": x.get("id"), "title": x.get("title"), "url": x.get("webpage_url") or (x.get("url") if str(x.get("url") or "").startswith("http") else (f"https://www.youtube.com/watch?v={x.get('id')}" if x.get("id") else None)), "duration": x.get("duration"), "uploader": x.get("uploader"), "thumbnail": x.get("thumbnail"), "source": x.get("extractor")} for x in (data or {}).get("entries", []) if x]}
    except Exception as exc:
        raise HTTPException(502, f"yt-dlp search failed: {type(exc).__name__}")

@app.get("/api/resolve")
def resolve(url: str = Query(min_length=8, max_length=2048)):
    source = _validate_source_url(url)
    try:
        import yt_dlp
    except ImportError:
        raise HTTPException(503, "Install yt-dlp to enable stream resolution")
    opts = {"quiet": True, "no_warnings": True, "format": "bestaudio/best", "noplaylist": True, "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(source, download=False)
        if not info or not info.get("url"):
            raise HTTPException(404, "No playable audio stream found")
        return {"url": info["url"], "title": info.get("title"), "duration": info.get("duration"), "extractor": info.get("extractor")}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"yt-dlp resolve failed: {type(exc).__name__}")
