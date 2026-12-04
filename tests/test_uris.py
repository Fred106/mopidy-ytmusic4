"""URI round-trip tests (no external deps). Run: python tests/test_uris.py"""
import importlib.util
import os

HERE = os.path.dirname(__file__)
SRC = os.path.join(HERE, os.pardir, "src", "mopidy_ytmusic")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SRC, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    uris = _load("uris")

    for fn, vid in [
        (uris.track_uri, "dQw4w9WgXcQ"),
        (uris.album_uri, "MPREb_YQg2"),
        (uris.artist_uri, "ACo5aed4pNl"),
        (uris.playlist_uri, "OLAK5uy"),
    ]:
        uri = fn(vid)
        kind, ref, q = uris.parse_uri(uri)
        assert ref == vid, (uri, kind, ref, q)
        assert q is None, (uri, q)

    uri = uris.search_uri("Oasis Wonderwall")
    kind, ref, q = uris.parse_uri(uri)
    assert kind == "search" and q == "Oasis Wonderwall", (kind, ref, q)

    kind, ref, q = uris.parse_uri("ytmusic://")
    assert kind == "home", kind

    kind, ref, q = uris.parse_uri("spotify:track:xxx")
    assert kind == "" and ref == "" and q is None, (kind, ref, q)

    print("test_uris: OK")


if __name__ == "__main__":
    main()
