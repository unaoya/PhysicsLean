# lean/

形式化の場所（ひな形）。Lean `v4.37.0-rc1`、Mathlib はタグ `v4.37.0-rc1`（`lakefile.lean`）。

写したファイルは、元の著作権・帰属の表示を保ち、直したものには印を付け、`../ATTRIBUTION.md` に一覧にする（Apache License 2.0 の条件）。

## 動かし方（手元の Mac で）

Mathlib は、手元の共有の場所 `~/LEAN_Projects/_mathlib/v4.37.0-rc1/.lake/packages` にあるものを使う（`lakefile.lean` の `packagesDir`）。
共有の場所では `lake update` をしない（指している全プロジェクトに響く）。このフォルダでも、`lake update` で Mathlib の版を動かさない。

    cd lean
    lake exe cache get   # Mathlib のキャッシュ（共有の場所に入る。そこで一度済んでいれば要らない）
    lake build

共有の場所を使う初回の手順は、まだ確かめていない（共有の場所は KodairaVanishing の作業で 2026-12-08 に作り始めた）。

## 確かめたこと

まだ無い（一度もビルドしていない）。
