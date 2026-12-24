#!/bin/sh
# Finder からダブルクリックで、このプロジェクトの照合画面を開く。
set -eu
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
exec python3 -B -I tools/bilingual.py serve --open
