#!/bin/sh
set -eu

# Checked against wezterm-nightly 20261223-234822-87907d7e on 2027-01-02:
# https://wezterm.org/installation.html
curl -fsSL https://apt.fury.io/wez/gpg.key | sudo gpg --yes --dearmor -o /usr/share/keyrings/wezterm-fury.gpg
printf '%s\n' 'Types: deb' 'URIs: https://apt.fury.io/wez/' 'Suites: *' 'Components: *' 'Signed-By: /usr/share/keyrings/wezterm-fury.gpg' | sudo tee /etc/apt/sources.list.d/wezterm.sources >/dev/null
sudo rm -f /etc/apt/sources.list.d/wezterm.list
sudo chmod 644 /usr/share/keyrings/wezterm-fury.gpg
sudo apt-get update
sudo apt-get install -y wezterm-nightly

wezterm --version
