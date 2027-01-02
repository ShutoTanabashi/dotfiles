#!/bin/sh
set -eu

# Checked against herdr v0.9.5 on 2027-01-02:
# https://herdr.dev/docs/install/
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT

curl -fsSL https://herdr.dev/install.sh -o "$tmp_dir/install.sh"
sh "$tmp_dir/install.sh"

"$HOME/.local/bin/herdr" --version
