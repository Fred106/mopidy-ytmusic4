"""YTMusicBackend — Mopidy 4 backend for YouTube Music.

Metadata:  ytmusicapi 1.x (public API only).
Streaming: yt-dlp (replaces the dead pytube signature decoder).
Auth:      ytmusicapi browser.json (headers + cookies); the cookies are
           also fed to yt-dlp so Premium accounts get Premium streams.
"""
from __future__ import annotations

import logging
import shutil
import threading
import time

import pykka
from mopidy import backend
from ytmusicapi import YTMusic

from . import uris
from .resolver import StreamResolver

logger = logging.getLogger(__name__)

META_TTL = 6 * 3600


class YTMusicBackend(pykka.ThreadingActor, backend.Backend):
    def __init__(self, config, audio):
        super().__init__()
        self.config = config
        self.audio = audio
        self.uri_schemes = [uris.SCHEME]

        auth_json = config["ytmusic"].get("auth_json")
        self.auth_json = str(auth_json) if auth_json else None

        if self.auth_json:
            try:
                self.api = YTMusic(self.auth_json)
                logger.info("ytmusic: authenticated mode (auth file %s)", self.auth_json)
            except Exception:
                logger.exception(
                    "ytmusic: failed to load auth file %s — falling back to guest mode",
                    self.auth_json,
                )
                self.api = YTMusic()
        else:
            logger.info("ytmusic: guest mode (no auth_json configured)")
            self.api = YTMusic()

        self.resolver = StreamResolver(self.auth_json)

        # yt-dlp needs a JS runtime (deno by default) for signature
        # solving; without it googlevideo answers 403 on every stream URL.
        if not shutil.which("deno"):
            logger.warning(
                "ytmusic: deno not found on PATH — stream URLs will likely "
                "be rejected (HTTP 403). Install deno or add its directory "
                "to the Mopidy service PATH, and keep yt-dlp-ejs installed."
            )

        from .library import YTMusicLibraryProvider
        from .playback import YTMusicPlaybackProvider
        from .playlists import YTMusicPlaylistsProvider

        # Mopidy 4: providers receive the backend in their constructor
        # (the Mopidy 3 attach_backend() mechanism is gone).
        self.library = YTMusicLibraryProvider(self)
        self.playback = YTMusicPlaybackProvider(self.audio, self)
        # PlaylistsProvider only makes sense with an authenticated account
        # (it lists the user's own library playlists).
        if self.auth_json:
            self.playlists = YTMusicPlaylistsProvider(self)

        self._meta_lock = threading.Lock()
        self._meta_cache: dict[str, tuple[float, object]] = {}

    def get_track_meta(self, video_id: str):
        """Cached song metadata (ytmusicapi get_song) as a Mopidy Track.

        ytmusicapi 1.x get_song(videoId) is the InnerTube *player* endpoint:
        it returns playabilityStatus/streamingData/videoDetails — NOT the
        parsed song dict of the 0.x plugin. Metadata for lookup comes from
        videoDetails (title/author/lengthSeconds); rich metadata (album,
        track number, art) is what search/browse results carry.
        """
        from mopidy.models import Artist, Track

        now = time.monotonic()
        with self._meta_lock:
            hit = self._meta_cache.get(video_id)
            if hit and hit[0] > now:
                return hit[1]
        try:
            raw = self.api.get_song(video_id)
        except Exception:
            logger.exception("ytmusic: get_song failed for %s", video_id)
            return None
        vd = (raw or {}).get("videoDetails") or {}
        if not vd.get("title"):
            return None
        try:
            length_ms = int(vd.get("lengthSeconds") or 0) * 1000 or None
        except (TypeError, ValueError):
            length_ms = None
        track = Track(
            uri=uris.track_uri(video_id),
            name=vd.get("title"),
            artists=[Artist(name=vd["author"])] if vd.get("author") else [],
            length=length_ms or None,
        )
        with self._meta_lock:
            self._meta_cache[video_id] = (now + META_TTL, track)
        return track

    def cache_track(self, track) -> None:
        """Remember full track metadata (from browse/search results) so the
        per-track lookups done by the MPD frontend can be served from cache
        instead of hitting the heavy get_song player endpoint."""
        if track is None or not track.uri:
            return
        kind, video_id, _ = uris.parse_uri(track.uri)
        if kind != "track" or not video_id:
            return
        now = time.monotonic()
        with self._meta_lock:
            self._meta_cache[video_id] = (now + META_TTL, track)
