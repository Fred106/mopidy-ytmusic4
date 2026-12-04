"""Standalone setup tool for Mopidy-YTMusic4.

Mopidy 4 removed the old argparse extension-CLI (mopidy.commands), so
auth setup is a console script instead of a `mopidyctl ytmusic` subcommand:

    mopidy-ytmusic-setup [--output /etc/mopidy/auth.json]

Run it as the user that runs Mopidy (or chown the result), then set
`auth_json` in [ytmusic] in mopidy.conf.
"""
from __future__ import annotations

import argparse
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="mopidy-ytmusic-setup",
        description="Create a ytmusicapi browser.json auth file for Mopidy-YTMusic4.",
    )
    ap.add_argument("--output", default="auth.json", help="where to write the auth file")
    args = ap.parse_args(argv)

    try:
        import ytmusicapi
        from ytmusicapi import YTMusic
    except ImportError:
        print("error: ytmusicapi is required (pip install ytmusicapi)", file=sys.stderr)
        return 1

    print(
        "Copy the request headers from a logged-in music.youtube.com session\n"
        "(see README.md / https://ytmusicapi.readthedocs.io/en/stable/setup/browser.html)\n"
        "and paste them below. The session stays valid for ~2 years unless you log out.\n"
    )
    try:
        headers_raw = input("headers> ").strip()
    except EOFError:
        print("error: no input", file=sys.stderr)
        return 1

    try:
        ytmusicapi.setup(filepath=args.output, headers_raw=headers_raw)
    except Exception as e:
        print(f"error: setup failed: {e}", file=sys.stderr)
        return 1

    try:
        y = YTMusic(args.output)
        y.search("test", limit=1)
        print(f"OK: auth file written to {args.output} and the session works.")
        print(f"Add to your mopidy.conf [ytmusic] section:  auth_json = {args.output}")
        return 0
    except Exception as e:
        print(f"WARNING: auth file written to {args.output} but validation failed: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
