# Mopidy-YTMusic4

YouTube Music backend for **Mopidy 4** — a rewrite of the abandoned
`mopidy-ytmusic` (v0.3.8, hard-pinned to Mopidy 3, dead pytube decoder,
broken ytmusicapi 0.x auth flow).

## Why another plugin

| Layer | Original (3.x) | This (4.0) |
|---|---|---|
| Mopidy | 3.x APIs, `Mopidy>=3,<4` pin | 4.0 (Pydantic models, `lookup_many`, Python >= 3.13) |
| Metadata | ytmusicapi 0.2x **private** API | ytmusicapi 1.12 **public** API |
| Streaming | pytube cipher (dead 2022) + regex-scraped player JS | **yt-dlp** (tracks YouTube's obfuscation) |
| Auth | 0.x header paste (broken under 1.x) | ytmusicapi `browser.json` (headers + cookies, ~2 yr validity) |

Guest mode works with no auth. With a `browser.json` from a logged-in
music.youtube.com session you get your library/playlists — and the same
cookies are passed to yt-dlp, so **Premium accounts get premium streams**.

## Install (development)

```bash
git clone https://github.com/Fred106/mopidy-ytmusic4.git && cd mopidy-ytmusic4
uv venv --python 3.13 .venv && uv pip install -e .
mopidy deps   # verify Mopidy 4 + ytmusic + yt-dlp
```

Production: `pip install` (or uv) into Mopidy's venv as the mopidy user.
Mopidy 4 needs Python >= 3.13 and GStreamer >= 1.26.

### Streaming runtime requirements (2026)

Since YouTube's 2025/2026 signature changes, a bare `pip install yt-dlp`
is **not enough** — stream URLs resolve but `googlevideo.com` answers
**HTTP 403** on every playback request ("GStreamer error: Forbidden" in
the Mopidy log). The working stack is:

- **deno** on the Mopidy service `PATH` (JS runtime for yt-dlp's EJS
  signature solver) — e.g. `curl -fsSL https://deno.land/install.sh | sh`
  and add `~/.deno/bin` to the systemd unit `Environment=PATH=...`
- **`yt-dlp-ejs`** (PyPI) — the EJS challenge-solver script distribution
- a recent **yt-dlp** (>= 2026.10)

The backend logs a warning at startup when `deno` is missing.

## Auth

```bash
mopidy-ytmusic-setup --output /etc/mopidy/auth.json
```

Then in `mopidy.conf`:

```ini
[ytmusic]
auth_json = /etc/mopidy/auth.json
```

Browser headers are copied exactly as documented at
https://ytmusicapi.readthedocs.io/en/stable/setup/browser.html
(Firefox: right-click a /browse request -> copy request headers).
The session stays valid ~2 years unless you log out.

Notes:
- OAuth (`ytmusicapi oauth`) works for the **metadata** layer but has no
  cookies for yt-dlp -> guest-quality streams. v0.1 therefore uses
  browser.json for everything. OAuth support is a v0.2 item.
- YouTube bot-checks datacenter/VPN IPs ("Sign in to confirm you're not
  a bot"). Run Mopidy where your residential IP is, or use a proxy.

## Status / roadmap

v0.1 (this scaffold): guest + authed playback, browse (home/search/artist/album/playlist), search, read-only playlists.
- **M1** — load under Mopidy 4.0.5 + verify ytmusicapi 1.x response shapes (home shelves, artist sections) against a live session
- **M2** — playback E2E: guest + premium, quality check, verify_track_url
- **M3** — mopidyctl subcommand (new Cyclopts CLI), OAuth metadata option
- **M4** — scrobble/history, playlist writes, PyPI release

## URI scheme

```
ytmusic://                     home shelves
ytmusic://search?q=<query>
ytmusic://artist/<browseId>
ytmusic://album/<browseId>
ytmusic://playlist/<playlistId>
ytmusic://track/<videoId>
```

## License

Apache-2.0 (same as the original). Original: OzymandiasTheGreat/mopidy-ytmusic.
