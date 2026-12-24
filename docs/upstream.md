# 参照している外部のリポジトリ

2026-12-24 に 手元の `_upstream/`（このリポジトリの外）へクローンした（履歴は付き、過去のファイルの中身は必要になった時に取得する形）。このフォルダにはコードを写していない。

| 手元の場所 | 元 | コミット | 日付 | Lean | 用途 |
|---|---|---|---|---|---|
| `_upstream/physlib` | [leanprover-community/physlib](https://github.com/leanprover-community/physlib) | `0dbc8f9` | 2026-12-24 | v4.37.1 | 本命。貢献先の候補 |
| `_upstream/Spectra` | [adambornemann-glitch/Spectra](https://github.com/adambornemann-glitch/Spectra) | `8dbaaf6` | 2026-07-10 | v4.31.0-rc1 | スペクトル定理、水素原子 |
| `_upstream/lean-spectral-theory` | [PalomarArchive/savarin--lean-spectral-theory](https://github.com/PalomarArchive/savarin--lean-spectral-theory--4a8d89f24640) | `d19e279` | 2026-08-31 | v4.33.0 | スペクトル定理と Stone の定理 |
| `_upstream/lean-mechanics` | [raphos-com/lean-mechanics](https://github.com/raphos-com/lean-mechanics) | `7e41dfe` | 2026-10-17 | v4.34.1 | 解析力学の定理 |
| `_mathlib/v4.38.0-rc2-tauceti-20261223/TauCeti` | [TauCetiProject/TauCeti](https://github.com/TauCetiProject/TauCeti) | `ab545a0` | 2026-12-23 | v4.38.0-rc2 | 主束、シンプレクティック幾何。既にある共有の写しを読む（`_upstream` には置かない） |

- Lean の版がそろっていないので、まとめて依存に入れない。まずはソースを読むために使う。ビルドしたのは physlib だけ（2026-12-24、`0dbc8f9`、既定の対象 `Physlib` と `QuantumInfo`。配布されているビルド済みファイルを使用。`PhyslibAlpha` は対象外）。
- 版を進めたら、この表のコミットを直す。
- コードを写す時は、`ATTRIBUTION.md` に元の先・コミット・パスを書く。
- `_upstream/physlib` の送り先（`origin`）は [unaoya/physlib](https://github.com/unaoya/physlib)、取り込み元（`upstream`）は本家。ビルドは `tools/physlib-build.command`。
- Physlib に送る時は、先に `AI-POLICY.md`、`AGENTS.md`、`docs/ReviewGuidelines.md` を読む。AI の利用は認められているが、内容の保証、文献の確認、査読者とのやりとりは人が行う決まりである。
