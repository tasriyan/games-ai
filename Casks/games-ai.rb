# Made by installer/packages.py from installer/homebrew/games-ai.rb. Changes made here are lost at the next release.
cask "games-ai" do
  arch arm: "arm64", intel: "x64"

  version "1.1.0"
  sha256 arm:   "aca568ad94c281da2120a9d517121dfa409da0dc7dc4ef9ac133a51251db3604",
         intel: "da16802a0c49a229cf3f050ac0e48cd9b311752233ff3629b71f18104e198547"

  url "https://github.com/tasriyan/games-ai/releases/download/v#{version}/Games-AI-#{version}-macos-#{arch}.pkg"
  name "Games-AI"
  desc "Five games with small AI features"
  homepage "https://github.com/tasriyan/games-ai"

  pkg "Games-AI-#{version}-macos-#{arch}.pkg"

  uninstall pkgutil: "io.github.tasriyan.games-ai",
            delete:  "/Applications/Games-AI"

  zap trash: "~/Library/Application Support/Games-AI"
end
