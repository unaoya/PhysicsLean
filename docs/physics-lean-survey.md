# 物理の Lean 形式化の調査

2026-12-24 時点。書き手は Claude（梅崎の依頼による調査）。

**確認した範囲**：GitHub の検索、各リポジトリの README とソースの見出し・宣言名、`sorry` と `axiom` の数え上げ。
**していないこと**：ビルド、`#print axioms`、定理の主張が意図どおりかの点検。「示している」と書いた所も、各リポジトリの記述とソースの見出しに基づく。

数は最新の版を浅く取得し、文字列として数えた概数である。「定理数」は `theorem` と `lemma` の数を指す。見たコミットは末尾の表にある。

## 1. 要点

1. 分野を横断する物理ライブラリとして育っているのは、見た範囲ではほぼ Physlib（旧 PhysLean / HepLean）だけである。
2. 専門のリポジトリは多い。統計力学、一般相対論、場の量子論の大きな定理は Physlib の外にある。
3. 量子力学は、有限次元（量子情報）が進んでいる。無限次元では、非有界作用素のスペクトル定理と Stone の定理が Physlib の Alpha と外部にある（本体にはまだない）。水素原子のスペクトルの決定は外部にある。（2026-12-24 訂正：Alpha にあることを見落としていた）
4. シンプレクティック幾何と Physlib の力学、主束の接続と Physlib の電磁気は、見た範囲ではつながっていない。

GitHub の検索では Lean のリポジトリが「physics」で 279 件、「quantum」で 628 件出る。後者には耐量子暗号などが混じり、前者には独自理論を「証明」したと称するものも混じる。

## 2. Physlib

<https://github.com/leanprover-community/physlib>（星 998、Lean v4.37.1、Apache 2.0）

| 部分 | 定理数 | 性格 |
|---|---:|---|
| `Physlib` | 約 9,300 | 査読の厳しい本体 |
| `PhyslibAlpha` | 約 13,200 | 軽い査読。AI による大規模な寄与も受け入れる |
| `QuantumInfo` | 約 2,000 | 量子情報。旧 Lean-QuantumInfo を統合したもので、規約は別 |

本体の分野別の定理数（概数）：

| 分野 | 定理数 | 分野 | 定理数 |
|---|---:|---|---:|
| 相対論 | 1,640 | 電磁気 | 370 |
| 場の量子論 | 1,180 | 弦理論 | 180 |
| 量子力学 | 1,030 | 統計力学 | 160 |
| 素粒子 | 940 | 宇宙論 | 120 |
| 古典力学 | 580 | 熱力学 | 24 |
| | | 流体力学 | 12 |

## 3. 分野別

### 3.1 量子力学

Physlib 本体（`Physlib/QuantumMechanics`）にあるもの：

- 調和振動子の固有状態と、1 次元での完全性（完全性の定理は Plancherel の定理を仮定として受け取る形）
- 角運動量の交換関係、Robertson–Schrödinger 型の不確定性関係
- 非有界作用素、本質的自己共役性、不足指数、Kato–Rellich の定理
- 自己共役作用素のスペクトルが実であること、スペクトル測度の定義
- 水素原子の（正則化した）Laplace–Runge–Lenz ベクトルの交換関係
- Pöschl–Teller ポテンシャルの無反射性

Alpha にあるもの：非有界自己共役作用素のスペクトル定理（`unboundedSpectralTheorem`）と Stone の定理（`stoneCandidateGenerator_reconstruction`。いずれも `ProbabilisticTheory/HilbertSpace/Unbounded`）、水素の束縛状態が共役作用素 H† の固有ベクトルであることと縮退度の下界、動径方程式の量子化、Clebsch–Gordan 係数、Wigner–Eckart の定理。

Physlib 本体で TODO または「まだない」と書かれているもの：

- 非有界自己共役作用素のスペクトル定理と、強連続な群に対する Stone の定理（ノルム連続な場合はある。上のとおり Alpha にはある）
- 水素ハミルトニアンの本質的自己共役性（d ≥ 3）、点スペクトル、連続スペクトル

外部：

| リポジトリ | 内容 | 注意 |
|---|---|---|
| [Spectra](https://github.com/adambornemann-glitch/Spectra) | スペクトル定理（2 通り）、Stone の定理、von Neumann の拡張理論、水素原子の自己共役性とスペクトル、Dirac 作用素。約 4,500 定理 | 星 1、2026-07 から更新なし。`sorry` は試作ファイルのみ |
| [lean-spectral-theory](https://github.com/PalomarArchive/savarin--lean-spectral-theory--4a8d89f24640) | 非有界作用素のスペクトル定理と Stone の定理。約 7,500 行 | 主張だけの Mathlib 依存ファイルがあり、読みやすい |
| [SpectralThm](https://github.com/oliver-butterley/SpectralThm) | 有界正規作用素のスペクトル定理 | README では進行中 |
| [many-body-schrodinger](https://github.com/open-many-body-research/many-body-schrodinger) | 原子のクーロン・ハミルトニアンの自己共役性（任意の電子数）、水素の基底エネルギー | AI を多用。紙の証明の部分は専門家の査読なし |

### 3.2 量子情報・量子計算（有限次元）

| リポジトリ | 内容 |
|---|---|
| [Lean-QuantumInfo](https://github.com/Timeroot/Lean-QuantumInfo) | 一般化量子 Stein の補題（[arXiv:2510.08672](https://arxiv.org/abs/2510.08672)）。Physlib に統合 |
| [lean-quantum](https://github.com/Hayata-Yamasaki-Group/lean-quantum) | 量子情報のエントロピー量とデータ処理不等式（[arXiv:2607.05492](https://arxiv.org/abs/2607.05492)） |
| [TNLean](https://github.com/LionSR/TNLean)、[QICLean](https://github.com/LionSR/QICLean) | テンソルネットワーク、面積則。TNLean は約 37,000 定理。大半がエージェントによる |
| [AxQM](https://github.com/Axiomatic-AI/AxQM) | Nielsen–Chuang に基づく証明のベンチマーク（[arXiv:2609.05157](https://arxiv.org/abs/2609.05157)）。論文だけを見た |
| [formal-quantum-computation](https://github.com/google-deepmind/formal-quantum-computation) | 量子プログラムの仕様と検証 |
| [QECLean](https://github.com/QECLean/QECLean) | 量子誤り訂正 |

Nielsen–Chuang の AI による自律的な形式化の報告もある（[arXiv:2612.02353](https://arxiv.org/abs/2612.02353)、概要だけを見た）。

### 3.3 古典力学・解析力学

Physlib：

- **ラグランジュ形式**：時間に依る滑らかなラグランジアンを接束 `TM` 上で定義する（`Lagrangian/Basic`）。配位空間がベクトル空間なら、作用の停留点と Euler–Lagrange 方程式の解が同値である。多様体では、停留点から方程式への向きだけがある（`Lagrangian/CriticalPoint`）。
- **ハミルトン形式**：相空間を余接束とし、その開集合上でハミルトニアンを定義する（`PhaseSpace/Basic`、`HamiltonianMechanics/Basic`）。ポアソン括弧は実内積空間の上だけで定義され、Jacobi 恒等式は TODO である。
- **個別の系**：調和振動子、減衰振動子、単振り子、剛体、波動方程式。
- **Alpha**：Souriau の運動量写像と Noether の定理（有限次元シンプレクティックベクトル空間）、ガリレイ群の質量コサイクル、中心力系の Liouville 可積分性、Hohmann 遷移軌道、Norton のドーム。Liouville–Arnold の定理はまだない。

外部：

| リポジトリ | 内容 |
|---|---|
| [lean-mechanics](https://github.com/raphos-com/lean-mechanics) | ℝⁿ 上の Noether の定理、Liouville の定理、Poincaré の回帰定理、連続体力学、構造力学。約 3,400 定理 |
| [Tau Ceti](https://github.com/TauCetiProject/TauCeti) | シンプレクティック多様体と Darboux の定理（darboux-lean の README による。直接は見ていない） |
| [darboux-lean](https://github.com/zblore/darboux-lean) | ℝ²ⁿ の開集合での Darboux の定理。既存の証明の比較が README にある |
| [symplectic-geometry](https://github.com/FormalCommons/symplectic-geometry) | AI エージェントによるシンプレクティック幾何のライブラリ。約 40,700 定理 |

### 3.4 電磁気

Physlib にあるもの：

- 電磁ポテンシャル、場の強さ、電場・磁場、ゲージ変換、ローレンツブースト
- 電磁ポテンシャルがラグランジアン密度の停留点であることと、Gauss・Ampère の法則の同値性（`Dynamics/IsExtrema`）
- 真空中の平面波、点電荷、無限に長い導線、超関数としての定式化

電磁ポテンシャルは、時空からローレンツベクトルへの関数として定義されている。U(1) 束の接続との関係は、冒頭の説明で触れられているだけである（`Kinematics/EMPotential`）。

一方、Alpha の `ClassicalFieldTheory/GaugeTheory/PrincipalBundle` には、滑らかな主 G 束の接続形式、切断による引き戻し、切断の取り替えでの変換則 A' = Ad(u⁻¹)A + u\*θ がある。Tau Ceti の主束を使っている。

外部は小さなものが多い。[maxwell-lean](https://github.com/dicipler-pixel/maxwell-lean) は、Maxwell の原典を彼の書いた順に追うものである。

### 3.5 相対論

- **特殊相対論（Physlib）**：ローレンツ群、SL(2,ℂ) による二重被覆、テンソルの添字記法、Weyl・Dirac スピノル、固有時、双子のパラドックス。
- **一般相対論（Alpha）**：座標での Christoffel 記号と曲率、Schwarzschild、Reissner–Nordström、線形化重力と平面重力波、FLRW 計量からの Friedmann 方程式の導出。

外部：

| リポジトリ | 内容 | 注意 |
|---|---|---|
| [pseudo-riemannian-lean](https://github.com/drdedge/pseudo-riemannian-lean) | 擬リーマン幾何、Kerr 解、Penrose の特異点定理。約 4,500 定理 | 仮定の一覧が文書にある |
| [singularity-theorems-formalization](https://github.com/iphysresearch/singularity-theorems-formalization) | ローレンツ幾何の収束と因果構造 | `sorry` 466 箇所は、すべて問題文のひな形（`platform/problem-templates`）にある |
| [lightlike](https://github.com/LightLikeProject/lightlike) | スピンフォームなど量子重力の数学、一般相対論の幾何 | 大半が AI。人の専門家の査読なしと明記 |

### 3.6 熱力学・統計力学

- **熱力学（Physlib）**：温度と、理想気体のエントロピー・断熱関係だけである。第二法則の体系的な扱いは見当たらない。
- **統計力学（Physlib）**：カノニカル分布、二準位系、常磁性体、ミクロカノニカル分布の理想気体。Alpha に Maxwell 分布と運動論がある。

外部：

| リポジトリ | 内容 | 注意 |
|---|---|---|
| [ThermodynamicsLean](https://github.com/or4nge19/ThermodynamicsLean) | Lieb–Yngvason の公理からのエントロピーの構成 | 未完。最後のコミットは 2025-10-26 |
| [ising-model](https://github.com/phasetr/ising-model) | GKS・FKG 不等式、クラスター展開、無限体積極限。約 9,300 定理 | リポジトリ直下にライセンスのファイルが見当たらない |
| [gibbs-measure](https://github.com/YaelDillies/gibbs-measure) | Gibbs 測度の定義（Georgii の本） | 存在の構成はまだ |
| [boltzmann-derivation](https://github.com/sairmath/boltzmann-derivation) | 剛体球系からの Boltzmann 方程式の導出（Deng–Hani–Ma）。約 230 万行 | |
| [anderson-ac-lean](https://github.com/ad-he-nx/anderson-ac-lean) | Anderson 模型の絶対連続スペクトル | |

### 3.7 場の理論

- **Physlib**：Wick の定理、量子異常の相殺条件、ゲージ場の代数的な扱い。解析的な側は Glimm–Jaffe の公理の定義程度である。

外部：

| リポジトリ | 内容 | 注意 |
|---|---|---|
| [OSforGFF](https://github.com/mrdouglasny/OSforGFF) | Gauss 自由場の構成と Osterwalder–Schrader 公理 | `sorry`・`axiom` なし |
| [OSreconstruction](https://github.com/xiyin137/OSreconstruction) | Osterwalder–Schrader 再構成定理 | 旧版の仮定に欠陥があり修正済み（4 節） |
| [pphi2](https://github.com/mrdouglasny/pphi2) | P(φ)₂ 模型の構成 | 進行中。ℝ² の主定理は名前の付いた公理 5 つに依存 |
| [AxiomaticConstructiveQuantumFieldTheory](https://github.com/P3r0o0/AxiomaticConstructiveQuantumFieldTheory) | PCT、スピンと統計、Haag–Ruelle 散乱、4 次元自由場 | |
| [hilbert6](https://github.com/hilbert6/hilbert6) | Haag–Kastler 公理、Reeh–Schlieder、冨田–竹崎理論 | `sorry` は確認した範囲で解説サイト側 |
| [LinearAQFT](https://github.com/etjoa002/LinearAQFT) | 自由スカラー場の局所 C\* 環の網 | `sorry` 64 箇所は、すべて主張だけの比較用ファイル（`verify/Challenge.lean`）にある |
| [seiberg-witten](https://github.com/mrdouglasny/seiberg-witten) | N=2 SU(2) の Seiberg–Witten 解 | 物理の仮定を仮定として明示。古典数学の公理が残る |
| [OpenAI-YM-20261028](https://github.com/yang-mills-group/OpenAI-YM-20261028) | 4 次元 Yang–Mills の構成。約 99 万行 | 人が読める証明への書き直しが [進行中](https://github.com/hairer/humanise-yang-mills)。その README では、全体のビルドと数学的監査は未完了 |

### 3.8 流体（参考）

Physlib は方程式の定義が中心である。外部では [leray-hopf](https://github.com/uda-lab/leray-hopf) が、3 次元 Navier–Stokes 方程式の Leray–Hopf 弱解の存在を示している。日本語の解説がある。`sorry` がライブラリ内の補助的なファイルに 6 箇所あるが、README は主定理が依存しないとしている。

## 4. 読むときの注意

- **`sorry` がなくても、主張が意図どおりとは限らない。** OSreconstruction の旧版では、スペクトル条件に入れた増大度の仮定が自由場ですら満たせないものだった（README に記録がある）。
- **`sorry` の数だけでは判断できない。** 主張だけを書いた比較用のファイル（Challenge など）や解説に `sorry` が入っていることがある。
- **AI が書いたものが多い。** 定義と仮定を人が見たかどうかを、リポジトリごとに確かめる。
- 使う前に、ビルド、`#print axioms`、主張の点検をする。

## 5. このプロジェクトで取り組めそうなこと

いずれも見立てであり、着手は決めていない。

1. **電磁気を U(1) 主束の接続として書く**：Alpha の主束の接続と、本体の `ElectromagneticPotential` を対応させる。
2. **シンプレクティック多様体上のハミルトン力学**：Physlib の余接束の相空間に標準シンプレクティック形式を載せ、ポアソン括弧につなぐ。
3. **ポアソン括弧の Jacobi 恒等式**：Physlib の TODO にある小さな課題。
4. **スペクトル定理と Physlib の量子力学**：Alpha と外部の証明を読み比べ、本体の `SpectralMeasure` などの定義との違いを整理する。

最初に読むなら、量子力学は `Physlib/QuantumMechanics/Operators`、解析力学は `Physlib/ClassicalMechanics/Lagrangian` と `PhaseSpace` がよい。

Lean の版：Physlib は v4.37.1、このプロジェクトの `lean/` はひな形のまま v4.37.0-rc1 である。Physlib を依存に加えるなら、版を合わせる必要がある。

## 6. 見たコミット

| リポジトリ | コミット | 日付 | Lean |
|---|---|---|---|
| leanprover-community/physlib | `0dbc8f9` | 2026-12-24 | v4.37.1 |
| adambornemann-glitch/Spectra | `8dbaaf6` | 2026-07-10 | v4.31.0-rc1 |
| PalomarArchive/savarin--lean-spectral-theory | `d19e279` | 2026-08-31 | v4.33.0 |
| oliver-butterley/SpectralThm | `648dbb5` | 2026-11-30 | v4.37.0-rc1 |
| open-many-body-research/many-body-schrodinger | `fbf2daf` | 2026-11-01 | v4.34.0-rc2 |
| Hayata-Yamasaki-Group/lean-quantum | `a1256b7` | 2026-10-28 | v4.29.0-rc6 |
| LionSR/TNLean | `d17a7ee` | 2026-12-23 | v4.37.0-rc2 |
| LionSR/QICLean | `7bde791` | 2026-12-23 | v4.37.0-rc2 |
| google-deepmind/formal-quantum-computation | `489edc7` | 2026-11-17 | v4.35.0 |
| QECLean/QECLean | `564bf7e` | 2026-12-09 | v4.36.0-rc2 |
| raphos-com/lean-mechanics | `7e41dfe` | 2026-10-17 | v4.34.1 |
| zblore/darboux-lean | `8671f3a` | 2026-11-11 | v4.35.0-rc3 |
| FormalCommons/symplectic-geometry | `b3661fc` | 2026-12-24 | v4.38.0-rc1 |
| dicipler-pixel/maxwell-lean | `36251da` | 2026-11-10 | v4.36.0-rc2 |
| drdedge/pseudo-riemannian-lean | `341d90e` | 2026-12-22 | v4.36.0 |
| iphysresearch/singularity-theorems-formalization | `235428c` | 2026-12-12 | v4.33.1 |
| LightLikeProject/lightlike | `0c175f5` | 2026-12-20 | v4.35.0 |
| or4nge19/ThermodynamicsLean | `47f768e` | 2025-10-26 | v4.24.0-rc1 |
| phasetr/ising-model | `bb1a2dd` | 2026-08-14 | v4.29.0 |
| YaelDillies/gibbs-measure | `8543dfa` | 2026-11-20 | v4.37.0-rc1 |
| sairmath/boltzmann-derivation | `195fc16` | 2026-12-16 | v4.35.0 |
| ad-he-nx/anderson-ac-lean | `24285cc` | 2026-12-22 | v4.35.0 |
| mrdouglasny/OSforGFF | `fef84a8` | 2026-08-31 | v4.33.0-rc1 |
| xiyin137/OSreconstruction | `cf0904e` | 2026-11-02 | v4.35.0-rc4 |
| mrdouglasny/pphi2 | `8350102` | 2026-10-08 | v4.30.0 |
| P3r0o0/AxiomaticConstructiveQuantumFieldTheory | `6e248d9` | 2026-12-04 | v4.36.0 |
| hilbert6/hilbert6 | `34b3a83` | 2026-12-19 | v4.36.0 |
| etjoa002/LinearAQFT | `62de82b` | 2026-11-09 | v4.36.0-rc1 |
| mrdouglasny/seiberg-witten | `5729361` | 2026-07-30 | v4.30.0 |
| yang-mills-group/OpenAI-YM-20261028 | `3456e5e` | 2026-11-05 | v4.32.0 |
| hairer/humanise-yang-mills | `bd402a7` | 2026-12-02 | v4.32.0 |
| uda-lab/leray-hopf | `e704400` | 2026-08-08 | v4.31.0-rc2 |
