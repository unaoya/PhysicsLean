#!/bin/sh
# 公開前の検査。非公開リポジトリの作業記録を配信物と分けて扱う。
# grh-lean の study/tools/publish_refactored.sh の検査を手本に、SPC4 向けに書いたもの。
#
# ルートで sh tools/check_publish.sh。_site があればその中身も照合する。
# 組み立て済みの別の場所を照合する場合は sh tools/check_publish.sh <ディレクトリ>。
# 1・2・5 の内容検査は Pages の対象と docs 直下の TeX に絞る。
# 除外設定・PDF の情報欄・コミットのメールはリポジトリ全体で確認する。
# 見るもの：
#   1. 手元のパス（/Users/…、~/…）・メールアドレス・IP アドレス（PDF は文字を取り出して見る）
#      ~/LEAN_Projects/_mathlib/ は数えない（共有の Mathlib の置き方の説明として、lean/ に書いてよいと決めたもの。2026-12-13）
#      127.0.0.1（ループバック。アニメーションが手元で開かれているかを判定するコード）も数えない（2026-12-14）
#   2. 作業用ファイル・非公開の資料への参照
#   3. .gitignore で外したはずのファイルが git に入っていないか
#   4. PDF の情報欄（作者・題など）
#   5. 対象パスの履歴と、全コミットの作者・コミッタのメールアドレス（git config の user.email 以外）
# 問題が無ければ「問題：0」で終わり、終了コードは 0。問題があれば 1。
set -efu
# PDF 名の空白を保つ。パターンの解釈は git に任せる。
IFS='
'
[ -d .git ] || [ -f .git ] || { echo "Git を使う場合に、プロジェクトの直下で実行してください。" >&2; exit 2; }
git rev-parse --show-toplevel >/dev/null || exit 2
[ "$#" -le 1 ] || { echo "使い方：sh tools/check_publish.sh [組み立て済みの場所]" >&2; exit 2; }
artifact=${1:-}
if [ -z "$artifact" ] && [ -d _site ]; then artifact=_site; fi

# .github/workflows/pages.yml の Assemble the site と合わせる。
# 2026-12-24　PDF の一覧に quantum-mechanics を加えた。
# 2026-12-25　classical-mechanics を加えた。
set -- site/ ':(glob)docs/*.tex'
for f in quantum-mechanics classical-mechanics; do
  set -- "$@" "docs/$f.pdf"
done
n=0
say() { echo "$*"; n=$((n + 1)); }

LEAK='/Users/|/home/[a-z]|~/[A-Za-z_.]|\.nosync|@gmail|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(com|jp|org|net|edu|ac\.jp)|[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}'
PRIV='CLAUDE\.md|AGENTS\.md|private/|docs/drafts|PROVENANCE\.md|writing-style\.md|doc-topics\.tsv|作業/|%[Ee]4%[Bb][Dd]%9[Cc]%[Ee]6%[Aa]5%[Aa][Dd](/|%2[Ff])'

# 例外と別の問題が同じ行にあることもある。許可した文字列だけを取り除く。
leaks() {
  sed 's|~/LEAN_Projects/_mathlib/||g; s|127\.0\.0\.1||g' | grep -E "$LEAK" || [ "$?" = 1 ]
}
matches() {
  git grep -nIE "$@" || [ "$?" = 1 ]
}

echo "== 1. 手元のパス・メールアドレス（いまの版）"
lines=$(matches "$LEAK" -- "$@")
hit=$(printf '%s\n' "$lines" | leaks)
[ -n "$hit" ] && { echo "$hit"; say "  上の行を直す"; }
for f in $(git -c core.quotepath=false ls-files -- "$@"); do
  case "$f" in *.pdf) ;; *) continue ;; esac
  if command -v pdftotext >/dev/null; then
    body=$(pdftotext "$f" -) || { say "  $f の文字を取り出せない"; continue; }
    hit=$(printf '%s\n' "$body" | leaks)
    [ -n "$hit" ] && { echo "$hit" | sed "s|^|  $f: |"; say "  $f の本文"; }
    if printf '%s\n' "$body" | grep -qE "$PRIV"; then say "  $f の非公開資料への参照"; fi
  else
    say "  pdftotext が無いので $f を見られない"
  fi
done

echo "== 2. 公開しないファイルへの参照"
hit=$(matches "$PRIV" -- "$@")
[ -n "$hit" ] && { echo "$hit"; say "  上の行を直す"; }

echo "== 3. 外したはずのファイル"
git ls-files -ci --exclude-standard | sed 's/^/  /' | grep . && say "  上のファイルを git rm --cached する"

echo "== 4. PDF の情報欄"
for f in $(git -c core.quotepath=false ls-files '*.pdf'); do
  if command -v pdfinfo >/dev/null; then
    info=$(pdfinfo "$f") || { say "  $f の情報欄を読めない"; continue; }
    printf '%s\n' "$info" | grep -E '^(Title|Subject|Keywords|Author|Creator|Producer):' | grep -vE ':[[:space:]]*$' | sed "s|^|  $f: |"
    printf '%s\n' "$info" | grep -E '^(Author|Title|Subject|Keywords):[[:space:]]*[^[:space:]]' >/dev/null && say "  $f の情報欄に中身がある（意図どおりか見る）"
  else
    say "  pdfinfo が無いので $f の情報欄を見られない"
  fi
done

echo "== 5. 公開対象と TeX の履歴・全コミットのメールアドレス"
commits=$(git rev-list --all -- "$@")
for c in $commits; do
  lines=$(matches "$LEAK" "$c" -- "$@")
  hit=$(printf '%s\n' "$lines" | leaks)
  [ -z "$hit" ] || say "  $c の公開対象の履歴を確認する"
done
# 手元の user.email は別途、公開前に確認する。
me=$(git config user.email || true)
git log --all --format='%ae%n%ce' | sort -u | while read -r e; do
  case "$e" in
    *@users.noreply.github.com|"$me") ;;
    *) echo "  コミットのメールアドレス：$e" ;;
  esac
done | grep . && say "  コミットのメールアドレスが公開される（GitHub の noreply にするかを決める）"

if [ -n "$artifact" ]; then
  echo "== 6. 組み立て済みの配信ファイル"
  python3 -B -I tools/check_site_files.py "$artifact" "$@" || say "  配信ファイルを確認する"
fi

echo "== 問題：$n"
[ "$n" -eq 0 ]
