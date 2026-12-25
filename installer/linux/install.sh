#!/bin/sh
# Games-AI @VERSION@ installer. Run it with:  sh <this file>
# Installs for the current user only and needs no root. The games are packed after the last line of this script.
set -eu

app="${GAMES_AI_APP:-$HOME/.local/opt/games-ai}"
bin="$HOME/.local/bin"
menu="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

case "${1:-}" in
    "") ;;
    *)  echo "Games-AI @VERSION@ installer"
        echo "Usage: sh $0"
        echo "Installs to $app (set GAMES_AI_APP to change it)."
        echo "To remove the games later: sh \"$app/uninstall.sh\""
        [ "$1" = "--help" ] && exit 0 || exit 2 ;;
esac

if [ -e "$app" ] && [ ! -f "$app/games.txt" ]; then
    echo "$app exists and is not a Games-AI folder. Set GAMES_AI_APP to install somewhere else." >&2
    exit 1
fi

echo "Installing Games-AI @VERSION@ to $app"
mkdir -p "$(dirname "$app")" "$bin" "$menu"
new="$app.new.$$"
trap 'rm -rf "$new"' EXIT
mkdir "$new"
start=$(awk '/^__GAMES_BELOW__$/ { print NR + 1; exit }' "$0")
tail -n "+$start" "$0" | tar -xz --no-same-owner -C "$new"

# Only now that everything is unpacked does an older version go.
if [ -d "$app" ]; then rm -rf "$app"; fi
mv "$new" "$app"

while IFS='|' read -r slug title about; do
    ln -sf "$app/$slug" "$bin/$slug"
    cat > "$menu/games-ai-$slug.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=$title
Comment=$about
Exec="$app/$slug"
Icon=$app/icons/$slug.png
Categories=Game;BoardGame;
Terminal=false
ENTRY
    echo "  $title  ($slug)"
done < "$app/games.txt"
if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database "$menu" || true; fi

echo "Done. The games are in your applications menu."
case ":$PATH:" in
    *":$bin:"*) ;;
    *) echo "To start them by name in a terminal, add $bin to your PATH." ;;
esac
echo "To remove them: sh \"$app/uninstall.sh\""
exit 0
__GAMES_BELOW__
