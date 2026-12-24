#!/bin/bash
# Physlib のビルドを試す。ダブルクリックで始まる。
# 記録：PhysicsLean/private/physlib-build.log、結果の要約：private/physlib-build-status.txt
# 何度実行してもよい（済んだ所からの続きになる）。Physlib のソースは変更しない。
export PATH="$HOME/.elan/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
here="$(cd "$(dirname "$0")/.." && pwd)"
repo="$(cd "$here/../_upstream/physlib" && pwd)" || { echo "Physlib が見つかりません"; exit 1; }
log="$here/private/physlib-build.log"
st="$here/private/physlib-build-status.txt"
mkdir -p "$here/private"
cd "$repo" || exit 1
: > "$log"
note(){ echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a "$st" "$log"; }
: > "$st"
command -v lake >/dev/null || { note "失敗：lake が見つかりません（elan の場所を確かめる）"; exit 1; }
note "開始 $(git rev-parse --short HEAD) / $(cat lean-toolchain)"
note "空き容量 $(df -h . | awk 'NR==2{print $4}')"
note "1/2 ビルド済みファイルの取得（lake exe get_cache）"
caffeinate -i lake exe get_cache 2>&1 | tee -a "$log"
note "取得の終了コード ${PIPESTATUS[0]}（0 以外でもビルドは続けられる）"
note "2/2 ビルド（lake build：Physlib と QuantumInfo）"
s=$(date +%s)
caffeinate -i lake build 2>&1 | tee -a "$log"
rc=${PIPESTATUS[0]}
note "ビルドの終了コード $rc、所要 $(( $(date +%s) - s )) 秒"
note "git の変更 $(git status --short | wc -l | tr -d ' ') 件、.lake の大きさ $(du -sh .lake | cut -f1)"
[ "$rc" = 0 ] && note "成功" || note "失敗"
echo "終わりました。この窓は閉じて構いません。"
