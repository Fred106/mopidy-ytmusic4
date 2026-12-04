#!/usr/bin/env bash
# M1 native install for Raspberry Pi OS (64-bit) Trixie — see M1.md
# Run as root. REPO = clone URL (or a local path) of this repository.
set -euo pipefail

REPO="${1:-/workspace/mopidy-ytmusic}"   # default: local copy (sandbox->Pi via scp/git)
PREFIX=/opt/mopidy-ytmusic
VENV="$PREFIX/.venv"

echo "==> system deps (GStreamer 1.26 + Python 3.13)"
apt-get update
apt-get install -y python3.13 python3.13-venv \
  gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-libav

echo "==> code"
if [ -d "$PREFIX/.git" ]; then
  git -C "$PREFIX" pull
else
  rm -rf "$PREFIX"
  git clone "$REPO" "$PREFIX"
fi

echo "==> venv + install"
python3.13 -m venv "$VENV"
"$VENV/bin/pip" install -U pip
"$VENV/bin/pip" install -e "$PREFIX"

echo "==> mopidy user"
id mopidy &>/dev/null || useradd -r -m -d /var/lib/mopidy -s /usr/sbin/nologin mopidy
mkdir -p /etc/mopidy
chown -R mopidy:mopidy "$PREFIX" /etc/mopidy

echo "==> verify"
"$VENV/bin/mopidy" deps || { echo "mopidy deps FAILED"; exit 1; }

echo
echo "M1 install done. Next (see M1.md):"
echo "  systemctl restart mopidy"
echo "  $VENV/bin/mopidy search \"Oasis Wonderwall\""
echo "  $VENV/bin/mopidy browse ytmusic://"
