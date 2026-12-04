"""Playback provider — resolve via yt-dlp, hand the signed URL to GStreamer.

Mopidy 4 style: only translate_uri() is overridden — the base class'
change_track() performs audio.set_uri() with the live/download flags from
is_live()/should_download(). Non-ytmusic URIs return None so Mopidy core
moves on to the next backend.
"""
from __future__ import annotations

import logging

from mopidy import backend

from . import uris

logger = logging.getLogger(__name__)


class YTMusicPlaybackProvider(backend.PlaybackProvider):
    def __init__(self, audio, backend):
        super().__init__(audio, backend)
        self._resolver = backend.resolver

    def translate_uri(self, uri):
        if not uri:
            return None
        text = uri if isinstance(uri, str) else str(uri)
        if not text.startswith(uris.ROOT_URI):
            return None
        kind, ref, _ = uris.parse_uri(text)
        if kind != "track" or not ref:
            return None
        url = self._resolver.resolve(ref)
        if not url:
            logger.error("ytmusic: could not resolve stream for %s", uri)
        return url

    def is_live(self, uri):
        u = uri if isinstance(uri, str) else str(uri or "")
        # Signed googlevideo streams: treat as live (no buffering, low latency).
        return "googlevideo.com" in u
