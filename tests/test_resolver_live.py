"""Live smoke test: ytmusicapi search -> yt-dlp stream resolution.

No Mopidy/GStreamer needed. Run: python tests/test_resolver_live.py
Expected to be bot-checked from datacenter IPs; run on a residential
machine (optionally with auth) for a full check.
"""
import importlib.util
import os
import sys
import urllib.request

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, os.pardir, "src", "mopidy_ytmusic")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SRC, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    resolver = _load("resolver")
    from ytmusicapi import YTMusic

    y = YTMusic()
    results = y.search("Oasis Wonderwall", limit=5)
    songs = [r for r in results if r.get("type") == "song" or r.get("videoId")]
    print(f"search: {len(songs)} song result(s)")
    if not songs:
        print("NO SONGS - search blocked or empty; cannot continue")
        return 1
    vid = songs[0]["videoId"]
    print(f"song: {songs[0].get('title')} [{vid}]")

    r = resolver.StreamResolver(None)
    url = r.resolve(vid)
    if not url:
        print("RESOLVE FAILED (expected from datacenter IP or transient block)")
        return 2
    print("resolved:", url[:100] + "...")

    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            print(
                f"HEAD {resp.status} {resp.headers.get('Content-Type')} "
                f"len={resp.headers.get('Content-Length')}"
            )
            return 0
    except Exception as e:
        print(f"HEAD failed: {type(e).__name__}: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
