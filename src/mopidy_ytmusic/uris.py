"""URI scheme helpers.

    ytmusic://                        root -> home shelves
    ytmusic://search?q=<query>        search results
    ytmusic://artist/<browseId>       artist page
    ytmusic://album/<browseId>        album tracks
    ytmusic://playlist/<playlistId>   playlist tracks
    ytmusic://track/<videoId>         a single song
"""
from __future__ import annotations

from urllib.parse import parse_qs, quote, unquote

SCHEME = "ytmusic"
_PREFIX = SCHEME + "://"
ROOT_URI = _PREFIX  # "ytmusic://" — home shelves (browse root)


def track_uri(video_id: str) -> str:
    return f"{_PREFIX}track/{video_id}"


def album_uri(browse_id: str) -> str:
    return f"{_PREFIX}album/{browse_id}"


def artist_uri(browse_id: str) -> str:
    return f"{_PREFIX}artist/{browse_id}"


def playlist_uri(playlist_id: str) -> str:
    return f"{_PREFIX}playlist/{playlist_id}"


def search_uri(query: str) -> str:
    return f"{_PREFIX}search?q={quote(query)}"


def parse_uri(uri: str) -> tuple[str, str, str | None]:
    """Return (kind, ref, query). kind == 'home' for the root uri."""
    if not uri or not uri.startswith(_PREFIX):
        return ("", "", None)
    rest = uri[len(_PREFIX):]
    path, _, query = rest.partition("?")
    parts = [p for p in unquote(path).split("/") if p]
    kind = parts[0] if parts else "home"
    ref = parts[1] if len(parts) > 1 else ""
    q = parse_qs(query).get("q", [""])[0] if query else ""
    return (kind, ref, q or None)
