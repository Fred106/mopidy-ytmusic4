# Changelog

## 0.1.0 — 2026-12-04

Initial public scaffold (rewrite of the abandoned `mopidy-ytmusic`).

- Mopidy 4 backend (Python >= 3.13, Pydantic models, `lookup_many`)
- Metadata via the ytmusicapi **1.12 public API** (home, search, artist,
  album, playlist, library playlists)
- Streaming via **yt-dlp** (no pytube) + `yt-dlp-ejs` signature solver
  (requires `deno` on the service PATH)
- Guest mode (no auth) and authenticated mode (`auth_json` browser session;
  Premium cookies are passed to yt-dlp for premium streams)
- `mopidy-ytmusic-setup` command to capture the browser auth file
- Read-only playlists (library + personal); playlist writes on the roadmap
- Track metadata caching in the library to keep per-track MPD lookups cheap
