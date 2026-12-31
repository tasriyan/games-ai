# Made by installer/packages.py from installer/homebrew/games-ai.rb. Changes made here are lost at the next release.
cask "games-ai" do
  arch arm: "arm64", intel: "x64"

  version "1.1.2"
  sha256 arm:   "fd131717d791d618e0197b9168b0944da2e5b347099480f46468082d193d6e7f",
         intel: "c107bbbf14e3f50ed82ce12de0cd10c2d3f7b883f5b41b856e6ffad85bc37388"

  url "https://github.com/tasriyan/games-ai/releases/download/v#{version}/Games-AI-#{version}-macos-#{arch}.pkg"
  name "Games-AI"
  desc "Five games with small AI features"
  homepage "https://github.com/tasriyan/games-ai"

  pkg "Games-AI-#{version}-macos-#{arch}.pkg"

  uninstall pkgutil: "io.github.tasriyan.games-ai",
            delete:  "/Applications/Games-AI"

  zap trash: "~/Library/Application Support/Games-AI"
end
