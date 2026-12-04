"""Mopidy-YTMusic4 — YouTube Music backend for Mopidy 4."""
from __future__ import annotations

import importlib.metadata
import logging
import pathlib

from mopidy import config, ext

logger = logging.getLogger(__name__)

try:
    __version__ = importlib.metadata.version("Mopidy-YTMusic4")
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.0.0-dev"


class Extension(ext.Extension):
    dist_name = "Mopidy-YTMusic4"
    ext_name = "ytmusic"
    version = __version__

    def get_default_config(self):
        return config.read(pathlib.Path(__file__).parent / "ext.conf")

    def get_config_schema(self):
        schema = super().get_config_schema()
        schema["auth_json"] = config.Path(optional=True)
        schema["playlist_item_limit"] = config.Integer(minimum=1, optional=True)
        schema["verify_track_url"] = config.Boolean(optional=True)
        return schema

    def get_command(self):
        # Mopidy 4 dropped the old argparse extension-CLI mechanism
        # (mopidy.commands removed in 4.0). Auth setup lives in the
        # standalone `mopidy-ytmusic-setup` console script instead.
        # Porting to the new Cyclopts-based mopidyctl subcommand is M3.
        return None

    def setup(self, registry):
        from .backend import YTMusicBackend

        registry.add("backend", YTMusicBackend)


# Compat alias: the legacy Mopidy-3 plugin (mopidy-ytmusic 0.3.8) is still
# installed system-wide on target machines and registers the same
# 'mopidy.ext' group entry point 'ytmusic' -> 'mopidy_ytmusic:YTMusicBackend'.
# Mopidy 4 dedupes entry points by name, so whichever record wins resolves to
# THIS module (venv shadows system site-packages). Exposing the Extension
# under the legacy attribute keeps that path loadable (Mopidy 4 requires the
# entry point to be an Extension subclass, not a bare backend).
YTMusicBackend = Extension
