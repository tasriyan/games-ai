# Made by installer/packages.py from installer/homebrew/games-ai.rb. Changes made here are lost at the next release.
cask "games-ai" do
  arch arm: "arm64", intel: "x64"

  version "1.1.1"
  sha256 arm:   "66246df77a38b64298b48265514fb30b5b0cf75e39a493688d8d888b4fdda871",
         intel: "92fa9045cd51bcfd4e0535b168c75cfccb599f204f560427f5eac497f6d57529"

  url "https://github.com/tasriyan/games-ai/releases/download/v#{version}/Games-AI-#{version}-macos-#{arch}.pkg"
  name "Games-AI"
  desc "Five games with small AI features"
  homepage "https://github.com/tasriyan/games-ai"

  pkg "Games-AI-#{version}-macos-#{arch}.pkg"

  uninstall pkgutil: "io.github.tasriyan.games-ai",
            delete:  "/Applications/Games-AI"

  zap trash: "~/Library/Application Support/Games-AI"
end
