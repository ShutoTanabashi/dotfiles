#!/bin/sh
set -eu

# Checked against microsoft/apm v1.0.2 on 2027-01-02:
# https://microsoft.github.io/apm/getting-started/installation/
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT

curl -fsSL https://aka.ms/apm-unix -o "$tmp_dir/install.sh"
APM_NO_MODIFY_PATH=1 sh "$tmp_dir/install.sh"

"$HOME/.local/bin/apm" --version
