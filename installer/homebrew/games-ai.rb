# Made by installer/packages.py from installer/homebrew/games-ai.rb. Changes made here are lost at the next release.
cask "games-ai" do
  arch arm: "arm64", intel: "x64"

  version "@VERSION@"
  sha256 arm:   "@SHA_ARM64@",
         intel: "@SHA_X64@"

  url "@BASE_URL@/Games-AI-#{version}-macos-#{arch}.pkg"
  name "Games-AI"
  desc "Four classic games reimagined with small AI features"
  homepage "https://github.com/tasriyan/games-ai"

  pkg "Games-AI-#{version}-macos-#{arch}.pkg"

  uninstall pkgutil: "io.github.tasriyan.games-ai",
            delete:  "/Applications/Games-AI"

  zap trash: "~/Library/Application Support/Games-AI"
end
