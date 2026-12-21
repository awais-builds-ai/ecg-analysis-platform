#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PATH="$PWD/.venv/bin:$PATH" MPLCONFIGDIR="$PWD/.crossbar/matplotlib"
mkdir -p .crossbar data_files/imported data_files/importing
cp configuration/config.json .crossbar/config.json
exec crossbar start --cbdir .crossbar
