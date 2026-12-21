#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec .venv/bin/python -m middleware.ospp_bg_scripts 2
