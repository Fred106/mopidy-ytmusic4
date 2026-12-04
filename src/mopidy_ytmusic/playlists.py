"""Playlists provider — read-only in v0.1 (authenticated accounts).

Mopidy 4 PlaylistsProvider API: as_list / get_items / lookup / refresh.
create / delete / save are stubbed (return None/False) — playlist writes
land in v0.2 via ytmusicapi create_playlist / edit_playlist /
add_playlist_items / remove_playlist_items.
"""
from __future__ import annotations

import logging

from mopidy import backend
from mopidy.models import Playlist, Ref

from . import uris
from .library import song_to_track

logger = logging.getLogger(__name__)


class YTMusicPlaylistsProvider(backend.PlaylistsProvider):
    def __init__(self, backend):
        super().__init__(backend)
        self._backend = backend

    def as_list(self):
        try:
            pls = self._backend.api.get_library_playlists() or []
        except Exception:
            logger.exception("ytmusic: get_library_playlists failed")
            return []
        out = []
        for p in pls:
            pid = p.get("playlistId")
            if not pid:
                continue
            out.append(
                Ref.playlist(uri=uris.playlist_uri(pid), name=p.get("title") or p.get("name") or "Playlist")
            )
        return out

    def get_items(self, uri):
        kind, ref, _ = uris.parse_uri(uri or "")
        if kind != "playlist" or not ref:
            return None
        try:
            data = self._backend.api.get_playlist(ref) or {}
        except Exception:
            logger.exception("ytmusic: playlist items failed for %s", ref)
            return None
        items = []
        for s in data.get("tracks") or []:
            t = song_to_track(s)
            if t is not None:
                items.append(Ref.track(uri=t.uri, name=t.name))
        return items

    def lookup(self, uri):
        kind, ref, _ = uris.parse_uri(uri or "")
        if kind != "playlist" or not ref:
            return None
        try:
            data = self._backend.api.get_playlist(ref) or {}
        except Exception:
            logger.exception("ytmusic: playlist lookup failed for %s", ref)
            return None
        tracks = [t for t in (song_to_track(s) for s in data.get("tracks") or []) if t]
        return Playlist(
            uri=uris.playlist_uri(ref),
            name=data.get("title") or data.get("name") or "Playlist",
            tracks=tracks,
        )

    def refresh(self):
        # ytmusicapi talks to the live API — nothing to refresh.
        return None

    # -- read-only stubs (v0.2) -------------------------------------------
    def create(self, name):
        logger.info("ytmusic: playlist create not supported in v0.1")
        return None

    def delete(self, uri):
        logger.info("ytmusic: playlist delete not supported in v0.1")
        return False

    def save(self, playlist):
        logger.info("ytmusic: playlist save not supported in v0.1")
        return None
