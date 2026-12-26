#!/bin/sh
# User-local source installation; no sudo, no cron changes.
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
dest=${1:-"$HOME/.local/share/bot-warfare-manager"}
python=${PYTHON:-python3}
"$python" -c 'import sys; assert sys.version_info >= (3,10)'
[ ! -e "$dest" ] || { echo "Destination already exists; choose a new directory" >&2; exit 1; }
mkdir -p "$(dirname "$dest")"
stage=$(mktemp -d "$(dirname "$dest")/.bw-install.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT HUP INT TERM
for name in manager config tools docs integrations installers manager_entry.py launch-manager.sh README.md; do
    cp -R "$src/$name" "$stage/"
done
[ ! -e "$dest" ] || exit 1
mv -T "$stage" "$dest"
echo "Installed to $dest; run: cd \"$dest\" && python3 -m manager --help"
