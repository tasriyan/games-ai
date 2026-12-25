#!/bin/sh
# Removes the Games-AI games. Saves are kept.
set -eu

app=$(cd "$(dirname "$0")" && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
if [ ! -f "$app/games.txt" ]; then
    echo "$app is not a Games-AI folder. Nothing was removed." >&2
    exit 1
fi

while IFS='|' read -r slug title about; do
    link="$HOME/.local/bin/$slug"
    if [ "$(readlink "$link" 2>/dev/null)" = "$app/$slug" ]; then rm -f "$link"; fi
    rm -f "$data/applications/games-ai-$slug.desktop"
done < "$app/games.txt"
rm -rf "$app"

echo "Games-AI was removed."
if [ -d "$data/games-ai" ]; then
    echo "Your saves and settings are still in $data/games-ai. Delete that folder if you do not want them."
fi
