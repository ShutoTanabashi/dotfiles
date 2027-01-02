#!/bin/sh
set -eu

# Checked against alacritty v0.17.0 on 2027-01-02:
# https://alacritty.org/
tag=$(curl -fsSLI https://github.com/alacritty/alacritty/releases/latest |
  awk 'tolower($1) == "location:" {print $2}' | tail -n 1 |
  sed 's|.*/||; s/\r$//')
tmp_dir=$(mktemp -d)
mount_point=""
cleanup() {
  if [ -n "$mount_point" ]; then
    hdiutil detach "$mount_point" -quiet || true
  fi
  rm -rf "$tmp_dir"
}
trap cleanup EXIT

curl -fsSL "https://github.com/alacritty/alacritty/releases/download/$tag/Alacritty-$tag.dmg" \
  -o "$tmp_dir/Alacritty.dmg"
mount_point=$(hdiutil attach "$tmp_dir/Alacritty.dmg" -nobrowse -readonly |
  awk -F '\t' '$3 != "" {print $3; exit}')

apps_dir="${ALACRITTY_INSTALL_DIR:-/Applications}"
if [ -e "$apps_dir/Alacritty.app" ]; then
  sudo rm -rf "$apps_dir/Alacritty.app"
fi
sudo cp -R "$mount_point/Alacritty.app" "$apps_dir/Alacritty.app"
sudo xattr -dr com.apple.quarantine "$apps_dir/Alacritty.app" 2>/dev/null || true

"$apps_dir/Alacritty.app/Contents/MacOS/alacritty" --version
