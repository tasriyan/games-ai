# Made by installer/packages.py from installer/homebrew/games-ai.rb. Changes made here are lost at the next release.
cask "games-ai" do
  arch arm: "arm64", intel: "x64"

  version "1.0.0"
  sha256 arm:   "ca2b41eaa2ad0e2ad3b291ccdf31e8c6f713e4f749aadf6768513c3f44239e5b",
         intel: "a03d04c1fa82f95abdc810f7549a1ef26a558bc669cb786e6e9ed209b6db5f59"

  url "https://github.com/tasriyan/games-ai/releases/download/v#{version}/Games-AI-#{version}-macos-#{arch}.pkg"
  name "Games-AI"
  desc "Four classic games reimagined with small AI features"
  homepage "https://github.com/tasriyan/games-ai"

  pkg "Games-AI-#{version}-macos-#{arch}.pkg"

  uninstall pkgutil: "io.github.tasriyan.games-ai",
            delete:  "/Applications/Games-AI"

  zap trash: "~/Library/Application Support/Games-AI"
end
