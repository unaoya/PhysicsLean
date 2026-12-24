# 写したファイルの出どころ

このリポジトリには、ほかのリポジトリから写したファイルがある。文書の道具は、2026-12-08 に SPC4（Naoya Umezaki のリポジトリ）から KodairaVanishing を経て写したもので、SPC4 のものは下の grh-lean から写して直したものである。SPC4 で直した所も含めて、下の表に書く。元の先、元の版、直したかどうかを、ここに一覧にする
（Apache License 2.0 の 4 節：直したファイルは、直したことを示す）。写したファイルの頭にも、出どころを一行書いてある。

## 文書の道具（grh-lean の `study/` から）

元：grh-lean（Naoya Umezaki のリポジトリ）の `study/`、コミット `892f4857dfb3d9c8fc416515b19df4f43229ccfb`。
Copyright (c) 2026 Naoya Umezaki、Apache License 2.0。写した日：2026-12-07。

| このリポジトリ | 元のパス | 直したか | 直した所 |
|---|---|---|---|
| `tools/tex_to_html.py` | `study/tools/tex_to_html.py` | 直した | 注釈の中のパスと、入口へのリンクの文字。定理の番号を文書全体の通しにする設定（`\counterwithout{definition}{section}`）を読む。pandoc に渡すマクロに `\paperref`・`\litref` を足した |
| `tools/block_tags.py` | `study/tools/block_tags.py` | 直した | `basis=` の値に `paper-statement`・`paper-proof` を足した。既定のパス |
| `tools/build_site.sh` | `study/tools/build_site.sh` | 直した（書き直し） | 版とソースの URL を使わない。文書の一覧を引数か `DOCS` で渡す。PDF へのリンクは `../pdf/` |
| `docs/sgkthm.sty` | `study/notes/sgkthm.sty` | 直していない | — |
| `docs/latexmkrc` | `study/notes/latexmkrc` | 直した | 作る文書の一覧（`@default_files`） |
| `docs/_template.tex` | `study/notes/endgame-grh.tex` の前文 | 直した | Lean のコードに沿う部分（行番号、再掲の環境など）を外し、`\paperref`・`\litref` と、表の列を左寄せにする `array` を足した |
| `.github/workflows/pages.yml` | `.github/workflows/pages.yml` | 直した | 公開するフォルダと PDF の一覧 |

## Lean

`lean/` は Lean 4 と Mathlib（Apache License 2.0、タグ `v4.37.0-rc1`）に依存する。依存として使うだけで、写していない。

ほかのリポジトリからコードを写した時は、
元の著作権・ライセンスの表示を保ち、直したファイルには頭に印を付け、ここに元の先・コミット・パス・直したかどうかを足す。
いまは、写したものは無い。

## 日英の照合（2026-12-15）

手元で日英の版と用語を照合する道具を追加し、HTML の生成時に一覧も作るよう tools/build_site.sh を変更した。

## MathProjectTemplate での変更（2026-12-15）

ProjectTemplate の 0610c1fcee1172543dcb757019769c9f193c13b1 をもとにした。上の表のうち docs/_template.tex の書き手と例の欄、.github/workflows/pages.yml の起動条件を変更した。Lean の骨組みと生成ツールは同じ版を使う。入口、執筆の決まり、除外設定を複数の書き手に合わせて調整した。作業手順、空のひな形、公開対象の点検と作業場所を作る道具を加えた。
