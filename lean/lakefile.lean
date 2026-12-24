import Lake
open Lake DSL

-- 形式化の場所（ひな形）。新しいプロジェクトでは、package と lean_lib の名前（PhysicsLean）と、ルートのファイル名を替える。
-- Lean と Mathlib は v4.37.0-rc1 に合わせる。上げる時は両方を一緒に変える。
-- 写したファイルは ../ATTRIBUTION.md に一覧にする（元の先・コミット・パス・直したかどうか）。
-- Mathlib とその依存は、手元の共有の場所（~/LEAN_Projects/_mathlib/v4.37.0-rc1）に置いたものを使う（2026-12-08、
-- プロジェクトごとに 7GB を複製しないため。KodairaVanishing と同じ形）。ほかの手元・CI でビルドする時は、packagesDir の行を消す。
package PhysicsLean where
  leanOptions := #[⟨`autoImplicit, false⟩]
  packagesDir := "../../_mathlib/v4.37.0-rc1/.lake/packages"

require mathlib from git
  "https://github.com/leanprover-community/mathlib4" @ "v4.37.0-rc1"

@[default_target]
lean_lib PhysicsLean where
