# PhysicsLean

物理の Lean 形式化を調べ、取り組むためのプロジェクト。2026-12-24 に `MathProjectTemplate` を複製して作った。

- [物理の Lean 形式化の調査](docs/physics-lean-survey.md)（2026-12-24）：Physlib と外部のリポジトリの分野別の状況、読むときの注意、取り組めそうなこと
- [参照している外部のリポジトリ](docs/upstream.md)：`_upstream` に置いたクローンとコミット
- [量子力学の公開ノート](docs/quantum-mechanics.tex)：執筆中。最初の題材は Stern–Gerlach の実験と ℂ²、回転と時空の対称性、時間発展の入口。PDF は `docs/` で `latexmk quantum-mechanics.tex`、HTML はルートで `sh tools/build_site.sh`
- [古典力学の公開ノート](docs/classical-mechanics.tex)：執筆中。ニュートンの三法則がどの仮定から出るかを整理する。枠組み（ハミルトン形式）、ガリレイ群の対称性、力の入力の順に三法則を導き、ラグランジュ形式と一般の配置空間も扱う
- [共同作業の手順](作業/運用.md)：作業の記録や下書きは手元だけに置き、このリポジトリには含めない
- [Lean の設定](lean/README.md)：ひな形のまま（Lean・Mathlib v4.37.0-rc1）。まだビルドしていない

最初に量子力学を勉強する（2026-12-24、利用者が決定）。何を形式化するかは決めていない。

## ライセンス

Apache License 2.0（[LICENSE](LICENSE)・[NOTICE](NOTICE)）。写したファイルの出どころは [ATTRIBUTION.md](ATTRIBUTION.md) にある。Physlib などの外部のコードは含まず、リンクで参照するだけである。
