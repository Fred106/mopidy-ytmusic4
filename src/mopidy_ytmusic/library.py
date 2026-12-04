"""Library provider — Mopidy browse/lookup/search on ytmusicapi 1.x.

Public ytmusicapi API only (no _send_request / navigation internals like
the 3.x plugin used), so ytmusicapi minor upgrades stay safe.

Mopidy 4 contract: browse() returns list[Ref]; search() takes a
Query (dict[SearchField, Iterable[value]]) and returns SearchResult | None;
root_directory (Ref.directory) MUST be set when browse is implemented.

NOTE (M1): a few response shapes (get_home shelves, get_artist sections)
are parsed defensively and must be verified against a live YTM session.
"""
from __future__ import annotations

import logging

from mopidy import backend
from mopidy.models import Album, Artist, Ref, SearchResult, Track

from . import uris

logger = logging.getLogger(__name__)


def parse_duration_ms(value) -> int | None:
    """ytmusicapi durations arrive as '3:45' / '1:02:03' strings or seconds.

    Mopidy 4 Track.length is DurationMs — return milliseconds.
    """
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            return int(value * 1000)
        total = 0
        for part in str(value).split(":"):
            total = total * 60 + int(part)
        return total * 1000
    except (TypeError, ValueError):
        return None


def song_to_track(song: dict) -> Track | None:
    """Map a ytmusicapi song dict to a Mopidy Track. None if unplayable.

    Mopidy 4 models require Track.uri — entries without a videoId are
    dropped rather than built as invalid models.
    """
    video_id = song.get("videoId")
    if not video_id:
        return None
    artists = []
    for a in song.get("artists") or []:
        if not a.get("name"):
            continue
        artists.append(
            Artist(name=a["name"], uri=uris.artist_uri(a["browseId"]) if a.get("browseId") else None)
        )
    album = song.get("album") or {}
    album_model = None
    if album.get("name") and album.get("browseId"):
        album_model = Album(
            uri=uris.album_uri(album["browseId"]),
            name=album["name"],
            artists=[Artist(name=a["name"]) for a in album.get("artists") or [] if a.get("name")],
        )
    return Track(
        uri=uris.track_uri(video_id),
        name=song.get("title"),
        artists=artists,
        album=album_model,
        length=parse_duration_ms(song.get("duration")),
        track_no=song.get("trackNumber"),
    )


def item_to_ref(item: dict) -> Ref | None:
    """Map a browse/search shelf item to a navigable Ref.

    Songs become track refs; playlists / artists / albums become
    directory refs (browsable via their ytmusic:// URI).
    """
    t = song_to_track(item)
    if t is not None:
        return Ref.track(uri=t.uri, name=t.name)
    pid = item.get("playlistId")
    if pid:
        return Ref.directory(
            uri=uris.playlist_uri(pid), name=item.get("title") or item.get("name") or "Playlist"
        )
    if item.get("browseId") and (item.get("name") or item.get("title")):
        return Ref.directory(
            uri=uris.artist_uri(item["browseId"]), name=item.get("name") or item.get("title")
        )
    return None


class YTMusicLibraryProvider(backend.LibraryProvider):
    def __init__(self, backend):
        super().__init__(backend)
        self._backend = backend
        self.root_directory = Ref.directory(uri=uris.ROOT_URI, name="YouTube Music")

    # -- browse -----------------------------------------------------------
    def browse(self, uri):
        kind, ref, query = uris.parse_uri(uri or "")
        api = self._backend.api
        try:
            if kind in ("", "home"):
                return self._browse_home(api)
            if kind == "search":
                return self._browse_search(api, query or "")
            if kind == "artist":
                return self._browse_artist(api, ref)
            if kind == "album":
                return self._browse_album(api, ref)
            if kind == "playlist":
                return self._browse_playlist(api, ref)
        except Exception:
            logger.exception("ytmusic: browse failed for %s", uri)
        return None

    def _browse_home(self, api):
        shelves = api.get_home() or []
        out = []
        for shelf in shelves:
            for item in shelf.get("contents") or []:
                r = item_to_ref(item)
                if r is not None:
                    out.append(r)
        return out

    def _browse_search(self, api, query):
        if not query:
            return []
        limit = int(self._backend.config["ytmusic"].get("playlist_item_limit", 100) or 100)
        results = api.search(query, limit=limit) or []
        out = []
        for r in results:
            rtype = r.get("type", "song")
            if rtype == "song":
                t = song_to_track(r)
                r = self._cache_and_ref(t) if t else None
            else:
                r = item_to_ref(r)
            if r is not None:
                out.append(r)
        return out

    def _browse_artist(self, api, browse_id):
        data = api.get_artist(browse_id) or {}
        out = []
        for section in ("singles", "albums"):
            for item in (data.get(section) or {}).get("contents") or []:
                r = item_to_ref(item)
                if r is not None:
                    out.append(r)
        return out

    def _browse_album(self, api, browse_id):
        data = api.get_album(browse_id) or {}
        return [
            self._cache_and_ref(t)
            for t in (song_to_track(s) for s in data.get("tracks") or [])
            if t
        ]

    def _browse_playlist(self, api, playlist_id):
        data = api.get_playlist(playlist_id) or {}
        return [
            self._cache_and_ref(t)
            for t in (song_to_track(s) for s in data.get("tracks") or [])
            if t
        ]

    def _cache_and_ref(self, t):
        """Cache the full Track from browse results, return a Ref for it.
        MPD clients do one library.lookup() per track row (lsinfo); without
        this cache each row would cost a heavy get_song player call."""
        self._backend.cache_track(t)
        return Ref.track(uri=t.uri, name=t.name)

    # -- lookup -----------------------------------------------------------
    def lookup(self, uri):
        return self.lookup_many([uri]).get(uri, [])

    def lookup_many(self, uris_):
        out: dict[str, list[Track]] = {}
        for uri in uris_ or []:
            kind, ref, _ = uris.parse_uri(uri or "")
            if kind != "track" or not ref:
                out[uri] = []
                continue
            t = self._backend.get_track_meta(ref)
            out[uri] = [t] if t else []
        return out

    # -- search -----------------------------------------------------------
    def search(self, query, uris=None, exact=False):
        """Mopidy 4 search: query is dict[SearchField, Iterable[value]]."""
        text = " ".join(v for vals in (query or {}).values() for v in (vals or []))
        text = text.strip()
        if not text:
            return None
        limit = int(self._backend.config["ytmusic"].get("playlist_item_limit", 100) or 100)
        try:
            results = self._backend.api.search(text, limit=limit) or []
        except Exception:
            logger.exception("ytmusic: search failed for %r", text)
            return None
        tracks = [
            t
            for t in (
                song_to_track(r) for r in results if (r.get("type") or "song") == "song"
            )
            if t
        ]
        for t in tracks:
            self._backend.cache_track(t)
        if not tracks:
            return None
        return SearchResult(tracks=tracks)
