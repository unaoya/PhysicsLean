#!/bin/sh
# docs/ の TeX の文書から、HTML のページ（site/<文書>/）を作り直す。PDF と同じソースから作る。
# grh-lean の study/tools/build_site.sh を、SPC4 向けに直したもの（さらに KodairaVanishing を経てひな形に写した）（ATTRIBUTION.md）。
#
# 使い方（プロジェクトの直下で）：sh tools/build_site.sh [文書の名前 …]
#   引数を省くと、下の DOCS の全部。文書の名前は docs/<名前>.tex の <名前>。
# 作るもの：site/<文書>/（節ごとのページ。tools/tex_to_html.py）。入口のページ site/index.html は手で書いたもので、触らない。
# 公開のサイト（.github/workflows/pages.yml）では、site/ の中身が根、その横に pdf/ が並ぶ。
# PDF へのリンクは ../pdf/<文書>.pdf（手元でファイルを開くと、PDF へのリンクだけ切れる）。
# PDF は作らない（PDF は docs/ で latexmk）。文書を直したら、latexmk とこの道具の両方を回す。
# 別の文書への \bref を足した時・見出しのラベルを足した時は、二回回す（行き先のページが分からないものが 0 になるまで）。
# Lean の宣言へのリンク（--edition・--source-url）は、まだ使わない（grh の宣言の表の道具が要る。写していない）。
# 2026-12-15　日英の進捗は日本語の生成条件に含めない。
python3 -B -I tools/bilingual.py report || echo "日英の一覧を更新できませんでした。日本語版の生成を続けます。" >&2
DOCS="${*:-quantum-mechanics classical-mechanics}"   # 文書を足したら、ここに名前を並べる（例：DOCS="${*:-<文書の名前>}"）
[ -n "$DOCS" ] || { echo "文書がまだ無い（tools/build_site.sh の DOCS に名前を足す）"; exit 0; }
mkdir -p site
for d in $DOCS; do
  PYTHONHASHSEED=0 python3 -I tools/tex_to_html.py docs/$d.tex site/$d --pdf ../pdf/$d.pdf --home ../ || exit 1
done
echo "作った：site/ の下の $DOCS"
