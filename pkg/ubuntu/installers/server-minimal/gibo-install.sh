#!/bin/sh
set -eu

# Checked against gibo v3.0.23 on 2027-01-02:
# https://github.com/simonwhitaker/gibo
go install github.com/simonwhitaker/gibo@latest

"$HOME/go/bin/gibo" version
